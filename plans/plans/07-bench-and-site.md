# Plan 07 — Shared host services, Bench, sites and apps

**Storage invariant:** Use the SQLite-backed capture/query design in Plan 03 after WP-04-A; no resident workspace mirror or legacy fallback.


<!-- task S01 -->

## 23 — S01: Host/session admission and lifecycle

Prerequisite: WP-07. Components: C01 C02 C03 C05.  Resource budgets: B01 B02 B03 B04 B08 B11 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_session_lifecycle.py` | 39 |
| `typescript/test/sessionLifecycle.test.ts` | 2 |


### RINT-01 — composition, activation and registration boundary (RA-09–12)

The actual baseline `extension.ts::activate` constructs TreeViewHelper, MCP, semantic tokens, Apps/AI providers, test controller, graph and log streamer, then registers commands in a single subscription list (328–438, 700–1122). `common/vscodeapi.ts::registerCommand` is a thin wrapper over VS Code registration, not a feature router. `stopCurrentClient` (264–289) and `deactivate` (1145–1152) terminate a client, not every view-owned read. The existing manifest contributes 23 commands, two webview views (`frappe_apps`, `frappe_ai_mcp`) and no notebook serializer. `openFileAtLine` and `peekHookLocations` are internal registered commands; keep them internal. Registration is not inferred from an implemented module or package.json contribution.

Reuse `activate`, `context.subscriptions`, the C01 session owner and C02 client; no second activation or generic command registry. Feature owner exports a narrow registration function or constructs its existing provider once from `activate`, passes only typed dependencies (current-context capture, guarded effect/navigation calls, bounded query calls), returns its disposable(s) to the extension lifetime. This is a new internal composition convention, not a required new module or public API. Keep actual existing command IDs, call sites and configuration; new IDs in the owning slices below are selected proposed internal/product IDs for previously absent capabilities. C01 validates one registration per ID and exact manifest/handler/menu agreement; register no later feature ID, handler, view or transport route early. Existing working functionality remains registered during the transition, with guards as their owning shared checkpoints land. No implicit capability from `when` or `enablement` conditions: runtime guard always runs, including calls from CodeLens, API or forged command invocation.

Two lifetimes: extension registrations/providers/controller/serializer last until deactivate; session leases, notifications, watcher subscriptions, current context and all request generations belong to the actual client epoch. Capture `{host identity, canonical authorized root, session epoch, selected site key or absent, selection revision, trust/authorization generation, capability snapshot}` using existing SIDX capture identity where applicable. Never derive target from a display label or current selection *after* await. On restart, root/interpreter/trust change or disconnect, increment/revoke epoch before asynchronous cleanup; deny new admission, cancel replaceable requests, detach client and clear published projections. Retire old client only after owned tasks exit; no new request using old handles; report admitted effect terminal status under original captured target, not new site. Repeated activation/deactivation or reconnect has exactly one registration/listener per owner. Existing `activeBenchApps`/site projections remain bounded per SIDX, not a revived catalogue. Do not alter P20 diagnostic transport, native Testing or MCP protocol semantics.

Static query requests: use C02 on actual private current language-client connection, closed per-route DTO, C03 checks captured session/scope and C05 lease. Match request ID, session epoch, selected qualified node, source/overlay revision and response generation before projection; send cancel via actual cancellation token and release only after producer exit. No generic arbitrary JSON method/command dispatch from UI. Live operations later additionally require C16 fresh confirmation and C15 independent principal/transport/effect qualification; connection identity alone is not live authorization. S01 establishes reuse and lifecycle only, not notebook/Inspector registration or live execution. `RINT-01` scope and tests are additive to all inherited bounds and SIDX-01. At exit collect actual registration receipt and manifest mapping; an unavailable native host qualification remains NOT RUN/BLOCKED, not assumed from compilation.

```mermaid
sequenceDiagram
  participant H as activate / C01
  participant F as Current feature owner
  participant C as C02 client
  participant P as C03 composition
  H->>F: Register once with bounded dependencies
  F->>H: Capture current authorized target
  F->>C: Named typed request + cancellation
  C->>P: Validate current connection and context
  P-->>C: Bounded result + captured generation
  C-->>F: Publish only if still current
  H->>F: Revoke epoch and dispose on teardown
  Note over F,P: Owned effects reconcile separately until actual exit
```

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Existing activation registration receipt and session epoch disposal only |
| `typescript/src/common/protocol.ts` | C02 | Actual client DTO validation and session/cancellation guard |
| `typescript/test/sessionLifecycle.test.ts` | VERIFY | Actual activation callback and repeated lifecycle test binding |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-S01-01** — `typescript/test/sessionLifecycle.test.ts` / `RINT-S01-01`. Fixture: Load actual activation module with real provider modules and instrument VS Code registerCommand/registerWebviewViewProvider/disposable/client APIs; manifest at current checkpoint Expected: Every contributed command maps one actual handler; internal openFileAtLine/peekHookLocations once; current Apps and AI providers exactly once; no later IDs; actual registration receipts equal manifest; deactivate twice then activate => no retired callbacks. Command: `node --test --test-name-pattern="^RINT-S01-01$" typescript/test/sessionLifecycle.test.ts`.
- **RINT-S01-02** — `typescript/test/sessionLifecycle.test.ts` / `RINT-S01-02`. Fixture: Hold current client A pending notification/request; restart to client B with different root/epoch, release A after B; dispose Expected: No A data or status published into B; actual A listeners detached; held operation ownership remains until actual exit; no local fallback, no duplicate client registration. Command: `node --test --test-name-pattern="^RINT-S01-02$" typescript/test/sessionLifecycle.test.ts`.

### SIDX-01 — shared host session

One engine/store identity per qualified session. Host retains selected current context, bounded pages and active requests only, no cached full app tree. Currentness/teardown guards and resource budgets remain; no new authority or fallback to local host. No new source scopes beyond existing lifecycle and prior WP-04-A cutover.

Reuse the session/admission work already done during diagnostics. Close only remaining host context/session and lifecycle gaps: one owner of compatible session identity (host, canonical Bench/workspace, roots, trust/interpreter), epoch, selected-site revision, watchers and client handles. Validate transport DTOs and lease/CPU admission; hold worker resources until exit, drain before incompatible replacement, explicit overload, no callback under lock. Metadata-ready may expose partial authorized structural results; workspace run requires source-ready or explicit blocked/partial. No duplicate engine or pool. Test same compatible root reuse, incompatible/third session admission, cold-index concurrency, cancellation and stale reply; verify exact B01/B02 etc bounds from shared contracts.

**C01 — Host composition/session:** Owned state: Compatible authorized context key (host, canonical Bench/workspace, roots, trust and interpreter identity); epoch and selected site revision; watchers and client handles. Operations: Acquire/dispose session lease; route explicit captured intent; batch watcher events, ack config; single activation owner. Guard: One owner of lifecycle, no engine or site data mirror. Drain old epoch before replacement if resident cap reached. Budgets: B01 B08 B10 B14 B15 B20 B22 B24 B30.

**C02 — Host protocol client:** Owned state: Connection-bound validated DTOs and transport IDs. Operations: Decode closed schema, route cancellation/status, compare current generation. Guard: No semantic reinterpretation or authority from ID; exact P20 spans/settings unchanged. Budgets: B06 B10 B20 B30.

**C03 — Python composition:** Owned state: Composition-owned engine session, admission ledger, injected services; separate standalone/CI. Operations: Acquire bounded leases and CPU slots, release after actual worker exit; no nested permit acquisition. Metadata-ready permits authorized supported open-source structural and known-metadata validation with explicitly partial relevant symbol coverage; mandatory syntax remains scheduled where eligible, including diagnostics-disabled ordinary rules or invalid app policy. Preserve existing participation exclusions and authorization; no clean claim for missing index. Full workspace cursor starts only at source-ready or reports blocked/partial when unavailable; recover on later source-ready event.. Guard: No global singleton or duplicate pool; no callback under lock; explicit overload. Budgets: B01 B02 B03 B04 B05 B11 B26 B30.

**C05 — Engine, index and storage:** Owned state: Existing FrappeEngine/CacheStore; normalized SQLite v7 guarded rows, bounded capture/query ports and committed identity; no resident workspace index. Operations: Bounded discovery/read/decode/update; commit epoch/revision; publish current view; bounded maintenance. Guard: No eager all-slot decode or duplicate index, no conditional field removal before parity; local storage only qualified. Budgets: B02 B03 B23 B25 B27 B28 B30.

### Implementation requirements

Documentation: developer-docs/architecture.md; developer-docs/protocols.md; developer-docs/security.md.

**Exit:** Reuse verified WP-06 composition; only missing whole-product host/session admission, client DTO and disposal; PB-01 cannot be bypassed or duplicated.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/common/session.ts | conditional CREATE or reuse existing owner | C01 | Reuse verified WP-06 composition; only missing whole-product host/session admission, client DTO and disposal; PB-01 cannot be bypassed or duplicated. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/protocol.ts | conditional CREATE or reuse existing owner | C02 | Reuse verified WP-06 composition; only missing whole-product host/session admission, client DTO and disposal; PB-01 cannot be bypassed or duplicated. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/server.ts | scoped MODIFY / retain if already sufficient | C01 | Reuse verified WP-06 composition; only missing whole-product host/session admission, client DTO and disposal; PB-01 cannot be bypassed or duplicated. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/extension.ts | scoped MODIFY / retain if already sufficient | C01 | Reuse verified WP-06 composition; only missing whole-product host/session admission, client DTO and disposal; PB-01 cannot be bypassed or duplicated. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | Reuse verified WP-06 composition; only missing whole-product host/session admission, client DTO and disposal; PB-01 cannot be bypassed or duplicated. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/mcp_stdio.py | scoped MODIFY / retain if already sufficient | C03 | Reuse verified WP-06 composition; only missing whole-product host/session admission, client DTO and disposal; PB-01 cannot be bypassed or duplicated. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/session.py | conditional CREATE or reuse existing owner | C03 | Reuse verified WP-06 composition; only missing whole-product host/session admission, client DTO and disposal; PB-01 cannot be bypassed or duplicated. | Reuse verified WP-06 module if created; if not, no creation without separate actual necessity and explicit path authorization under owning whole-product slice; PB-01 remains WP-06-only. |
| python/tests/test_session_lifecycle.py | conditional CREATE or reuse existing owner | VERIFY | Targeted actual shared lifecycle/authorization test evidence only | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/sessionLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | Targeted actual shared lifecycle/authorization test evidence only | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/architecture.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/protocols.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/security.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `S01` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task S02 -->

## 24 — S02: Host effect admission and dispatch

Prerequisite: S01. Components: C16 C02 C01.  Resource budgets: B14 B15 B16 B19 B20 B21 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 32 |


### RINT-01 — actual Bench dispatch, not a disconnected effect utility

`extension.ts::runBenchTerminalCommand` (64–112) formats a command and creates a terminal; it can fall back from shell integration to `sendText`. Existing `switchSite`, `benchMigrate`, `benchBuild`, `benchClearCache`, `benchConsole` directly use it (894–994); `bench_commands.ts` discovers a Bench, `bench_terminal_core.ts` performs shell quoting/dispatch. A terminal launch is not proof of readiness, execution or success. At S02 bind *these actual callers* to C16's shared effect gateway: use typed operation and exact argv/native adapter qualified for host, capture root/site/app, preview and confirmation as required by B01/B02, validate current trust, capability and conflict reservation at dispatch, and attribute actual terminal receipt. Keep interactive console arbitrary-effect semantics and user-owned terminal ownership; use existing safe qualified terminal dispatch only, never interpolate raw input or guess executable/fallback. No new Bench operations before their owner checkpoint. Existing `reindexBench` and `syncSkills` and configuration actions retain their already approved separate owners and exact guards; no generalized command execution wrapper. Existing default-site action is separate from editor selection; if qualification is incomplete withhold native change rather than assume success. S02 path amendment admits `extension.ts` only for moving/wiring existing effects to C16, not later registrations. One finite-effect admission per actual dispatch, consume confirmation once; cancel-before zero effects, cancel-after indeterminate until actual exit/reconciliation. No auto queue/retry. S03 renderer messages call these same owner functions through explicit guarded UI intent; no direct terminal creation inside renderer/provider. Qualify native process observation at owning F003/F006/F007, not from mock.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01/C16 | Existing Bench switch/default/migrate/build/cache/console handler wiring to shared C16 owner only |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-S02-01** — `typescript/test/benchEffects.test.ts` / `RINT-S02-01`. Fixture: Invoke actual registered existing migrate/build/cache/console/default-site command through activation host; use captured A then change to B before dispatch, deny trust, repeat confirmation Expected: No dispatch before fresh confirmation; stale/denied/replayed zero; one exact qualified argv/target for accepted operation; terminal existence not success; no second handler or generic shell interpolation. Command: `node --test --test-name-pattern="^RINT-S02-01$" typescript/test/benchEffects.test.ts`.
- **RINT-S02-02** — `typescript/test/benchEffects.test.ts` / `RINT-S02-02`. Fixture: Cancel existing qualified terminal operation before/after dispatch; delayed child exit; second same-Bench mutation Expected: Before zero spawn; after indeterminate retained reservation until actual exit; conflict busy; no unowned terminal kill or automatic retry. Command: `node --test --test-name-pattern="^RINT-S02-02$" typescript/test/benchEffects.test.ts`.

Close the remaining shared host effect admission/dispatch gaps, not a new command framework. Separate read projection from explicit effect intent, capture host/Bench/site/source identity, selected context and actual capability; preview least scope, require exact confirmation, revalidate freshness before execution. Dispatch through existing owner; serialize/retain owned process or edit lifecycle until actual outcome, distinguish partial/unknown from success, never replay an uncertain operation. No implicit privileged shell, path widening, credentials disclosure or current-context retargeting. Test denied/stale/replayed intent, cancellation, mismatched target and actual cleanup.

**C16 — Host effect gateway:** Owned state: Host effect intent, exact target, conflict lease, outcome and process identity. Operations: Validate capability, trust, confirmation and target at admission/effect; bounded output and reconcile. Guard: No generic shell fallback, no background mutation, no retry of unknown effect. Budgets: B14 B15 B16 B19 B30.

**C02 — Host protocol client:** Owned state: Connection-bound validated DTOs and transport IDs. Operations: Decode closed schema, route cancellation/status, compare current generation. Guard: No semantic reinterpretation or authority from ID; exact P20 spans/settings unchanged. Budgets: B06 B10 B20 B30.

**C01 — Host composition/session:** Owned state: Compatible authorized context key (host, canonical Bench/workspace, roots, trust and interpreter identity); epoch and selected site revision; watchers and client handles. Operations: Acquire/dispose session lease; route explicit captured intent; batch watcher events, ack config; single activation owner. Guard: One owner of lifecycle, no engine or site data mirror. Drain old epoch before replacement if resident cap reached. Budgets: B01 B08 B10 B14 B15 B20 B22 B24 B30.

### Implementation requirements

Documentation: developer-docs/architecture.md; developer-docs/protocols.md; developer-docs/security.md.

**Exit:** Use existing captured intent/gateway; exact target, confirmation, cancellation, owned process, result; no independent command route.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/effects.ts | conditional CREATE or reuse existing owner | C16 | Use existing captured intent/gateway; exact target, confirmation, cancellation, owned process, result; no independent command route. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | Use existing captured intent/gateway; exact target, confirmation, cancellation, owned process, result; no independent command route. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_terminal_core.ts | scoped MODIFY / retain if already sufficient | C16 | Use existing captured intent/gateway; exact target, confirmation, cancellation, owned process, result; no independent command route. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/types.ts | scoped MODIFY / retain if already sufficient | C02 | Use existing captured intent/gateway; exact target, confirmation, cancellation, owned process, result; no independent command route. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | Targeted actual shared lifecycle/authorization test evidence only | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/architecture.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/protocols.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/security.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `S02` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task S03 -->

## 25 — S03: Shared webview lifecycle

Prerequisite: S02. Components: C20 C02.  Resource budgets: B08 B10 B16 B18 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_server.py` | 1 |
| `typescript/test/webviewLifecycle.test.ts` | 20 |


### RINT-01 — bind shared lifecycle to all three existing providers (RA-12)

Existing providers are concrete consumers, not examples: Apps `resolveWebviewView` 96–163 / `postState` 165–205 / `dispose` 206–208; AI 35–82 / 84–131 / 132–134; Graph `show` 14–65 / `dispose` 67–70. All three are created by `extension.ts` and use `webview_utils.ts::createWebviewCsp`. Apps and AI set `retainContextWhenHidden:true` at registration; Graph requests it when creating panel. Apps and AI await reads then inspect only `this.view`, so an old response can publish into another instance. Graph awaits initial query before creating/revealing a panel, calls itself on center, and posts after another await without generation check. Current `openPath`/`openFileAtLine` accept renderer path strings; `extension.ts::openFrappeDirFile` and `openFileAtLine` test filesystem existence, not authorized ancestry. The AI action map is a finite list but does not make the command safe. SIDX-01 has already removed full App DTOs at WP-04-A; do not resurrect `serializeApp` of all apps. Reinspect actual post-WP-04-A implementation and preserve its bounded page routes. Bind the existing three providers at S03, not just create a utility and postpone real usage.

Use existing C20 `webview_session.ts` (conditional create already admitted) and `webview_utils.ts`; each actual resolved view/panel owns one session and disposable group. C01 owns actual client epoch, C20 owns per-view identity, view generation, readiness, selection, pending request IDs, cancellation, bounded page/token map and subscriptions. On resolve invalidate/dispose previous view session before binding exactly one receive, visibility, disposal subscription; only new instance can post. Ready handshake: host initializes current `viewId`, `viewGeneration`, `epoch` in nonce-protected boot state, renderer returns exact ready envelope; no authority from renderer echo. Host's actual event source and session binding must match. Initial graph `show` captures selection *before* request and invalidates prior center requests; no panel creation after dispose or obsolete capture. Use a closure referencing exact owner instance in every continuation; test with controlled out-of-order promises. On hide cancel replaceable reads, revoke page/nav tokens and release heavy DTOs/cursors and timers; renderer drops graph/rows/filter result DOM and releases pointer/drag callbacks, preserve only bounded selection/filter for same qualified context. Prefer not retaining hidden renderer context; if necessary prove actual release within bounds. On show requery current state; no effect replay. On dispose detach state subscription/receive/visibility/dispose and clear panel/current selection once; provider `dispose` cleans any live session in addition to long-lived subscription. No new work on draining; no termination of unrelated Bench processes, test runs or user terminal.

Closed ingress envelope `{type, viewId, generation, requestId, payload}`. `type` from per-view fixed union; exact keys and value types, finite integer line/count values if present, UTF-8 size <=256 KiB (B10), reject unknown fields including arbitrary `command`, `path`, `url`, `site`, `principal`, `extensions`. No `eval`, dynamic method dispatch, or user-supplied action ID resolving arbitrary registered command. `ready` and replaceable `refresh/page/search/center` are read requests, effect actions delegate explicit host preview and admission; reserve B08 8 active views, 2 replaceable reads/view, 16 queued UI intents/view (effects never queued), B10 32 ordinary outstanding host custom reads, B06 200 items/1 MiB per page and at most 32 continuations/session idle 60 s, B09 4 MiB/view and 16 MiB aggregate, B21 warm service/render qualification and B24 lifecycle stress. Count serialized bytes and active handles, not just arrays; close query leases after each page, no transaction across renderer await. Unknown/oversize/stale/busy/denied explicit no-effect result. Event source, currentness and trust validate before queries or side effects; same checks after awaits and immediately before dispatch/publish.

Navigation: host creates opaque per-page action tokens bound to typed authorized source locator/qualified node, captured revision/range, action kind, session/view generation; renderer sends only token. Resolve token once at action time, verify source proof, same host, authorized canonical root including realpath/URI containment and denylist (existing `security.py` semantics / C04), check exact range and revision, never infer filename from basename or silently select extension. Do not pass renderer raw path to `openFrappeDirFile`, `openFileAtLine` or `peekHookLocations`; guard direct command arguments too by qualified current source identity and scope (CodeLens origin still untrusted input). Unknown or stale locator denies, no arbitrary path/file picker fallback, no shell. Copy name is bounded known displayed text only, no credential/hidden metadata or raw renderer text. Existing app graph links resolve qualified node identity, not same-name label; original graph semantics preserved until F070. AI `exportMcp`, `syncSkills`, `reindexBench` fixed actions call existing guarded commands; log button only shows bounded/redacted output, no secret in message or copied data. Keep existing approved explicit credential export behavior only under its original host owner, no token exposed to renderer. Apply shared guard to all old message pairs in `tracking/integration-source-routes.csv`; no legacy permissive handler remains. Add only later-owned message cases in owning slice.

CSP nonce per document, default-src none, localResourceRoots minimal (empty if inline-only), no network, no inline event handlers, no dynamic script/style/HTML from metadata. Existing `innerHTML` uses only fixed trusted static SVG templates where verified, metadata via textContent/DOM attributes with validated values. Graph labels/SVG attributes, Apps names/fields and AI error/log/hook path text inert. Untrusted labels cannot become HTML, URLs, CSS or command strings. Preserve high-contrast/theme and keyboard flows. No new renderer/service dependency or parallel view owner. Runtime test must load actual provider module and exercise actual message handler and renderer producer; pure utility tests alone insufficient. RINT-01 admits only provider/extension/tree helper/navigation proof and existing registration option changes, no dashboard redesign or later feature activation. F015/F063/F070/F066–F080 reuse same session policy; F074 extends actual AI provider at its existing checkpoint.

```mermaid
flowchart TD
  E[Renderer message] --> D[Closed type and byte decoder]
  D --> C{Actual view and current session?}
  C -->|No| X[Reject with no effect]
  C -->|Yes| K{Allowed typed action?}
  K -->|Read| Q[Bounded current query]
  K -->|Navigate| N[Resolve host-issued locator and reauthorize]
  K -->|Effect| P[Native preview and C16 admission]
  Q --> R{Same instance and generation?}
  R -->|No| X
  R -->|Yes| V[Inert bounded page]
  N -->|Denied or stale| X
```

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/views/apps_webview.ts` | C20/C18 | Existing Apps provider and renderer message/lifecycle cutover; retain SIDX paging |
| `typescript/src/views/ai_mcp_webview.ts` | C20/C24 | Existing AI provider and renderer guards, fixed existing actions only |
| `typescript/src/views/doctype_graph_webview.ts` | C20/C21 | Existing graph provider lifecycle, safe typed navigation and stale-response guard only |
| `typescript/src/extension.ts` | C01 | Existing provider registration options, injection and existing source navigation command authorization only |
| `typescript/src/tree_view_helper.ts` | C02/C18 | Existing read requests currentness and qualified locator resolution only; preserve SIDX |
| `typescript/src/common/protocol.ts` | C02 | Closed existing message and current connection DTOs only |
| `python/lsp_server.py` | C03 | Existing graph read route qualified target and context proof; no new feature route |
| `python/tests/test_server.py` | VERIFY | Actual stdio graph/source navigation rejection and currentness tests |
| `typescript/test/webviewLifecycle.test.ts` | VERIFY | Load actual three providers and real handlers, renderer producer and scope tests |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-S03-01** — `typescript/test/webviewLifecycle.test.ts` / `RINT-S03-01`. Fixture: Instantiate actual Apps, AI and Graph providers with deterministic fake VS Code views and real renderer boot; enumerate each current message kind Expected: Each allowed producer has exactly one closed handler; unrecognized/extra keys/raw command/path/URL/extension/foreign view/stale generation/oversize 262145-byte request => zero query/effect/navigation; no old permissive path. Command: `node --test --test-name-pattern="^RINT-S03-01$" typescript/test/webviewLifecycle.test.ts`.
- **RINT-S03-02** — `typescript/test/webviewLifecycle.test.ts` / `RINT-S03-02`. Fixture: View A starts delayed data read; hide/dispose/re-resolve view B, resolve A last; graph center X then Y; release X last Expected: No A/X publication, panel recreation, stale selection or cursor; B/Y current page only; old listener and lease disposed; exactly one actual receive/visibility binding per view. Command: `node --test --test-name-pattern="^RINT-S03-02$" typescript/test/webviewLifecycle.test.ts`.
- **RINT-S03-03** — `typescript/test/webviewLifecycle.test.ts` / `RINT-S03-03`. Fixture: Host issues qualified source locator token, inject ../, external symlink, same basename other app, old revision, invalid line, forged token and direct openFileAtLine/peekHookLocations args Expected: Only exact current authorized locator navigates; reject unauthorized direct command too; no arbitrary path read, no fallback guessed file; clipboard only bounded known nonsecret text. Command: `node --test --test-name-pattern="^RINT-S03-03$" typescript/test/webviewLifecycle.test.ts`.
- **RINT-S03-04** — `typescript/test/webviewLifecycle.test.ts` / `RINT-S03-04`. Fixture: Render malicious label <img src=x onerror=alert(1)>, script-like SVG label, hostile hook error and URL; inspect real generated markup/DOM Expected: No executable metadata, no untrusted innerHTML, nonce CSP and minimal roots; hostile content inert, keyboard/theme retained; no hidden network or command. Command: `node --test --test-name-pattern="^RINT-S03-04$" typescript/test/webviewLifecycle.test.ts`.
- **RINT-S03-05** — `typescript/test/webviewLifecycle.test.ts` / `RINT-S03-05`. Fixture: 1000 show/hide/close/switch cycles, 8 active then ninth, 2 pending reads then replace, 16 UI intents, 32 outstanding host reads, 4 MiB per view and 16 MiB aggregate Expected: B08/B09/B10 admission and release, old listeners/timers/leases zero attributable, renderer/host separately measured B24; no effect queue, no old page mirror, no unrelated process termination. Command: `node --test --test-name-pattern="^RINT-S03-05$" typescript/test/webviewLifecycle.test.ts`.
- **RINT-S03-PY01** — `python/tests/test_server.py` / `TestLspServerEndToEnd::test_rint_s03_py01`. Fixture: Actual stdio handshake and typed graph request; foreign root/path, stale epoch, same name in two apps, unknown key Expected: Only authorized qualified graph page; wrong/stale/extra fields rejected; no unguarded path navigation or full index DTO. Command: `python -m pytest -q python/tests/test_server.py::TestLspServerEndToEnd::test_rint_s03_py01`.

Use the existing host webview owner and shared UI transport rather than duplicate semantic stores. Bind view/request/response to current session identity and generation; validate closed message schemas, inert DOM rendering and authorized navigation. Dispose listener/worker resources on close or replacement, drop old async replies and bound projection size. No new engine/index, no authority from view ID or file existence. Test repeated view open/close, forged/stale messages, out-of-scope navigation, disposal and retained resource count.

**C20 — Shared webview host/renderer contract:** Owned state: Shared webview message, view generation, presentation cache. Operations: Validate closed DTO, theme/keyboard/CSP, bounded pages, cancel on hide/dispose. Guard: No duplicate event listeners, untrusted HTML, source data mirror or direct effect. Budgets: B06 B08 B09 B10 B20 B24 B30.

**C02 — Host protocol client:** Owned state: Connection-bound validated DTOs and transport IDs. Operations: Decode closed schema, route cancellation/status, compare current generation. Guard: No semantic reinterpretation or authority from ID; exact P20 spans/settings unchanged. Budgets: B06 B10 B20 B30.

### Implementation requirements

Documentation: developer-docs/architecture.md; developer-docs/protocols.md; developer-docs/security.md.

**Exit:** Shared message guard, CSP, generation and dispose; no business semantics in renderer; no custom UI if native suffices.

### UI layout and interaction implementation — Shared presentation lifecycle

Use existing native VS Code TreeView, QuickPick, status bar, Testing, Notebook and Output surfaces wherever they cover the approved workflow. Rich detail remains a focused projection of shared facts, not a new app, parallel Desk UI or a new semantic provider. In the frozen source, `FrappeAppsWebviewProvider.resolveWebviewView` (apps_webview.ts:97–158), `FrappeAiWebviewProvider.resolveWebviewView` (ai_mcp_webview.ts:36–79) and `DocTypeGraphPanel.show` (doctype_graph_webview.ts:14–64) each already attach message handlers. Centralize lifecycle responsibilities only at this admitted shared checkpoint; migrate individual consumers in their admitted feature slices. Existing message names are not new authority.

```mermaid
sequenceDiagram
    participant V as Native or rich view
    participant H as Captured host context
    participant O as Existing owning service
    V->>H: Select context and bounded read intent
    H->>H: Validate scope, generation, message and limits
    H->>O: Read only authorized projection
    O-->>H: Page and coverage with provenance
    alt View and context still current
        H-->>V: Display bounded inert data
    else Superseded, hidden or disposed
        H->>H: Discard obsolete projection and release on actual exit
    end
    V->>H: Explicit effect preview or navigation
    H->>H: Separate currentness and authorization checks
```

Each surface exposes the actual qualified context; explicit busy/loading, empty, partial/unknown, denied, unsupported, stale, canceled, failed/disconnected states are distinguishable. Retain same-context filters only; never restore another site's projection. Use VS Code theme tokens and high-contrast contrast/focus, labeled controls, keyboard traversal and focus return; never convey meaning by color alone. Untrusted content is inert text. For webviews use existing CSP and closed typed messages; verify exact target/path and epoch in the host, not only in the browser. Enforce B06 (200 whole records/1 MiB, 32 cursors/session, 60 s idle), B08 (8 active views, 2 replaceable reads and 16 queued UI intents per view; effects not queued), B09 (4 MiB retained data/view, 16 MiB aggregate), B10 (256 KiB closed request, 32 ordinary outstanding reads), B21 (p95 250 ms service and 500 ms first render, max 2 s, 100 samples after 5 warmups), and B30. A canceled worker remains counted until actual exit. None of these budgets change existing LSP/MCP protocol limits. In the existing S03 acceptance cases, verify forged/oversize/stale messages, latest-generation delivery, keyboard/high contrast, repeated hide/close/reopen and lease/listener release; actual render and resource proof is required.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/webview_session.ts`, `typescript/src/views/webview_utils.ts`, `typescript/test/webviewLifecycle.test.ts`. No new source path is authorized.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/views/webview_session.ts | conditional CREATE or reuse existing owner | C20 | Shared message guard, CSP, generation and dispose; no business semantics in renderer; no custom UI if native suffices. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/webview_utils.ts | scoped MODIFY / retain if already sufficient | C20 | Shared message guard, CSP, generation and dispose; no business semantics in renderer; no custom UI if native suffices. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/webviewLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | Targeted actual shared lifecycle/authorization test evidence only | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/architecture.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/protocols.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/security.md | conditional CREATE or reuse existing owner | DOC | Verified shared contract documentation only; publication gate DOC-01 | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `S03` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F012 -->

## 26 — I-F012: Automatic Bench & Cross-App Import Resolution

Prerequisite: S03. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_bench_engine.py` | 8 |
| `typescript/test/benchEffects.test.ts` | 18 |


### RINT-01 — current Bench discovery integration

Reuse actual `extension.ts::runServer`/`discoverBenchLocation`, C01 session and C05 site_context; update status/metadata projection only through existing owner. Do not launch a second discoverer or auto-change Pylance settings. Explicit root choice when ambiguous, no local fallback on remote disconnect. Existing interpreter/watch/notification handlers must publish only matching captured epoch; test registration and restart with actual activation callback. No new command needed unless existing qualified UI requires explicit root selection; use existing native QuickPick and status surface, not speculative command contribution.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F012 existing handler binding / owned registration and disposal; no unrelated activation change |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Bind only current owned action or observation in existing Apps/Dashboard projection when available; no early Dashboard creation |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 14 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Use DB root/app and module-origin exact queries, no recursive import crawler, no resident app source inventory. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F012 — Automatic Bench & Cross-App Import Resolution**

Existing status: PARTIAL. Existing source evidence: typescript/src/commands/bench_commands.ts: discoverBenchLocation; python/frappe_engine/bench_graph.py: FrappeEngine.initialize and _resolve_site_context; typescript/src/common/server.ts: handles configured extraPaths for server environment.

Gap to close (verify actual checkout): Bench discovery and own cross-app indexing exist; automatic Pylance/Pyright extraPaths and interpreter setup not established. No cross-remote runtime verification. Do not count manually configured server extraPaths as Pylance configuration.

Approved scope: Dependency — workspace/remote roots and static import resolution only.

Required result: Detect nested app, bench and remote workspace; propose interpreter/import paths without mutating env. Additive r0.1.1 requirements: RF-P02-C021: Support source-only mode and explicit workspace/bench/site context across qualified local/WSL/SSH/container combinations; show remote path ownership and capability gaps; never fall back to local execution.

Negative/edge cases: Ambiguous roots; symlink; WSL/SSH/container URI; Pylance unavailable; user-owned settings must not be overwritten. Additional explicit edge/negative acceptance: RF-P02-C021: Remote disconnect, ambiguous root or unsupported platform → Source-only capability where safe; no local fallback or unqualified platform claim

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use C01/C05 existing Bench discovery and semantic index; no separate TS index or recursive import crawler. Resolve workspace URI through owning extension host, canonical root and authorized ancestry; distinguish nested app path, Bench candidates, source-only root, unavailable or ambiguous. Require explicit root choice when more than one valid Bench is possible; do not select by basename or silently widen workspace. Symlink resolution must be qualified on same host and remain within authorized root; deny escape. Remote WSL/SSH/container path identities are host-specific, never convert remote URI into a local execution path. Display detected interpreter and import roots as a reviewable suggestion from observed app/Bench environment, including unknowns; do not mutate Python/Pylance user settings or environment, install tools or claim Pylance integration from server extraPaths alone. If native Python tooling unavailable, retain qualified own source-only semantic features; no false import resolution. If host disconnects, revoke remote action eligibility and show unavailable/partial; source-only only for still authorized captured data, no local fallback. Reuse compatible analysis session and enforce B01 cold/resident caps; busy is explicit, no eviction of active worker or user-owned terminals. Installed platform/ABI, path case and interpreter behavior require independent qualification; no blanket support claims.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 12 parents; 14 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Automatic Bench & Cross-App Import Resolution. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F012 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/models/FrappeApp.ts | scoped MODIFY / retain if already sufficient | C18 | F012 only: existing app identity/provenance projection; no independent store. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/site_context.py | scoped MODIFY / retain if already sufficient | C05 | F012 only: selected site observation and identity only; no independent session. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F012 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_bench_engine.py | scoped MODIFY / retain if already sufficient | VERIFY | F012 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F012 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F012 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F012` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F011 -->

## 27 — I-F011: Site Switcher (Status Bar)

Prerequisite: I-F012. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 23 |


### RINT-01 — existing switchSite registration

Keep `frappe-vscode.switchSite` ID and status bar binding; replace actual inline selection handler in `extension.ts` with C18 `bench_ui.ts` scoped current context handler, call existing site-list route and C01 context change, revalidate site before commit. Editor switch never executes `bench use`; distinct explicit reviewed CLI default change only via C16 qualified effect. Current client/epoch guard before status update and context ack, no stale selection, no retarget of in-flight effects. Native command actual registration and status action must invoke same owner exactly once; no new duplicate switch command.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F011 existing handler binding / owned registration and disposal; no unrelated activation change |
| `typescript/src/tree_view_helper.ts` | C02/C18 | Current site list and config ack wiring only |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 12 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Selected site changes captured scope generation/membership filters, never rebuilds a per-site full index or mutates CLI default. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F011 — Site Switcher (Status Bar)**

Existing status: PARTIAL. Existing source evidence: typescript/src/extension.ts: siteStatusBarItem, switchSite, updateActiveSiteUI; python/frappe_engine/bench_graph.py: configure_editor, get_available_sites.

Gap to close (verify actual checkout): Site status and switching implemented; developer_mode status missing.

Approved scope: Dependency — active site facts only.

Required result: Pick a site and update context-dependent views; separately set Bench default only by explicit action. Additive r0.1.1 requirements: RF-P02-C014: Editor site selection is independent of bench use; show bench and site identity and CLI default if observed; explicit separate default-change action; captured in-flight operation target cannot change.

Negative/edge cases: Two benches same site name; removed site; cancelled pick; late response from previous site; different CLI default. Additional explicit edge/negative acceptance: RF-P02-C014: Same site name in two benches, site removed, stale default response → Resolve by qualified context or reject; never redirect effect

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use C01 selected context identity and C18 native status/selector; a site key is host + canonical Bench + exact native site identity, never display name alone. Status shows Bench/site and separately observed CLI default (unknown when unavailable). Selection commits only after authorized scope/current generation and actual discovered site validated; cancel preserves current selection. It changes editor context generation, clears stale dependent projections and reissues qualified reads, without invoking bench use or setting any CLI/global config. Native default change is a distinct explicit reviewed C16 action, guarded by target and observed currentness; verify the default independently before showing success. No implicit default change on editor switch, even if default differs. Removed site invalidates selection with explicit unavailable state and no silent alternate. In-flight effects remain bound to captured target; reject stale responses for current projection, report actual terminal status under original target. Selection never grants site access, switches credentials, starts a second same-root index or triggers live workbench reads. Source-only context shows unavailable site and disabled site effects.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 11 parents; 12 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Site Switcher (Status Bar). No new effect authority.

### UI layout and interaction implementation — Editor context switcher

```text
Status bar: [Bench: alpha / remote-A] [Site: a.example.test ▾] [Dev mode: observed]
QuickPick:  Choose editor site (alpha / remote-A)
  a.example.test   selected
  b.example.test
  CLI default: a.example.test (observed separately)
  Change CLI default…  (distinct authorized operation)
```
Bind native picker and status to captured canonical host/Bench/site. Current editor selection is not a CLI default setter. Cancel restores the prior selection; removed/disconnected sites show unavailable rather than selecting another. Update the context generation before requesting new projections. Source-only remains an explicit state. Separate actual default changes from ordinary selection and re-observe actual default before reporting success.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/common/status.ts`, `typescript/src/commands/bench_ui.ts`, `typescript/test/benchEffects.test.ts`. No new source path is authorized.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F011 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F011 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F011 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F011 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F011 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F011 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F011` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F009 -->

## 28 — I-F009: Environment Health Check

Prerequisite: I-F011. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_bench_engine.py` | 8 |
| `typescript/test/benchEffects.test.ts` | 21 |


### RINT-01 — health command activation

Add exact `frappe-vscode.checkBenchHealth` contributed command and actual handler in activation delegating existing C18 bench_ui and C16/C15 qualified scoped probes. Use current captured host/root/site, independent health observations, unknown not healthy, no repair/installation automatically. Existing bench_bridge helpers only qualified narrow read; no general subprocess fallback. Dashboard F010 later calls same health owner. Test actual command dispatch, denied/unsupported no probe, switch context during delayed response no stale publication.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F009 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for checkBenchHealth; no other manifest changes |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Bind only current owned action or observation in existing Apps/Dashboard projection when available; no early Dashboard creation |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 17 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Counts and status from selected SQL aggregate/current scope; observed live health remains separate. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F009 — Environment Health Check**

Existing status: PENDING. Existing source evidence: typescript/src/commands/bench_commands.ts: discoverBenchLocation checks directory layout and bench find; typescript/src/testing/frappeTestController.ts: resolveBenchExecutable.

Gap to close (verify actual checkout): Discovery is not a MariaDB/Redis/Node/Yarn/Python health check; no fix-prompt workflow.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Detect actual Python, Bench, database/Redis and asset tooling capabilities; explain failure with targeted repair guidance. Additive r0.1.1 requirements: RF-P02-C020: Inspect observed Bench environment/worker/scheduler health; bounded source-linked status, qualified explicit enable/disable/trigger/maintenance operations only where existing scope and version allow. Open native Desk job/schedule/Recorder UI; no duplicate live dashboards or purge.

Negative/edge cases: CLI absent; multiple envs; socket vs TCP; unsupported DB; timeout; untrusted workspace does not probe executables. Additional explicit edge/negative acceptance: RF-P02-C020: Unknown command, disconnected service, revoked permission or unsupported scheduler trigger → No inferred status or auto-purge; unsupported operation blocked

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C18 health projection, C01/C16 authorized host capabilities and B01 root selection. Health is per observed environment: interpreter, Bench executable, Python/Node/Yarn or applicable asset tool, DB backend/connectivity (socket vs TCP qualified), Redis, worker and scheduler status, with evidence source, target and observation time. Separate absent, unsupported, denied, timeout, stale, disconnected, malformed and observed healthy/unhealthy; directory existence or prior success is not current health. No executable probes in untrusted workspace, no implicit installs/repair/credential reads or silent alternate interpreter/host. Bound read work by B13 where live site operations apply, B16 output, B19 redaction; no raw config/queue payload retention. Offer targeted repair guidance without executing it. Scheduler enable/disable/trigger only individually qualified explicit captured-site actions, validated job identity and fresh permission; no inferred scheduler state from worker status, unknown job or disabled scheduler blocks unsupported trigger. After command independently observe resulting status or acknowledge only the observed qualified trigger outcome; cancellation after dispatch indeterminate, no duplicate trigger. Maintenance mode routes F002; F072 scaffolds only. Native Desk job/schedule/Recorder links use verified site and native route, no generic job dashboard, queue editor, purge or queue payload projection. Separate F003 process ownership, F010 overview and F006 recipes; no repeated probe per view. B14/B30 leases and cancellation preserve other sites.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 12 parents; 17 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Environment Health Check. No new effect authority.

### UI layout and interaction implementation — Health check projection

List interpreter, Bench, asset tooling, DB, Redis, workers and scheduler using actual qualified observations. Each row has name, observed state, provenance/reason and refresh status; unknown/denied/timeout/disconnected never green healthy. Actionable repair guidance is text or separate qualified explicit operation, not automatic provisioning. Show site/Bench scope and actual observation generation.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F009 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F009 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F009 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/bench_bridge.py | scoped MODIFY / retain if already sufficient | C15 | F009 only: qualified capability observation only for F009. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_bench_engine.py | scoped MODIFY / retain if already sufficient | VERIFY | F009 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F009 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F009 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F009` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F001 -->

## 29 — I-F001: Site Management

Prerequisite: I-F009. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 34 |


### RINT-01 — site lifecycle command activation

Contribute/register `frappe-vscode.newSite`, `frappe-vscode.dropSite`, `frappe-vscode.addSiteHostMapping` (last only when independently qualified). C18 `bench_ui.ts` builds typed captured preview; C16/bench_commands executes exact qualified adapter and observes separate discovery. Existing status/site selection independent; optional install F004 later, no pre-registration or hidden install. Actual host opens explicit command and invokes one exact registered handler; no raw name/path shell interpolation, no default/selection change by default, privilege/host mapping separately authorized and unavailable if unsupported. Same handler used in F010 Dashboard later.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F001 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for newSite, dropSite, addSiteHostMapping; no other manifest changes |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 20 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

New/drop site targets use observed authorized identity; DB index presence never grants native action. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F001 — Site Management**

Existing status: PARTIAL. Existing source evidence: typescript/src/extension.ts: switchSite registers bench use for the selected default site. package.json contributes the command.

Gap to close (verify actual checkout): new-site, drop-site, add-to-hosts not contributed or registered.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Create a fresh named site and list it only after command success; switch the selected context and verify the intended site; drop only the explicitly confirmed disposable site. Additive r0.1.1 requirements: RF-P02-C013: Visible + New Site in site management; capture Bench/host, validate site name/path and DB capability, optionally select apps and CLI default separately; show progress, confirm, verify independent discovery, optionally select newly created site. RF-P02-C046: Retain original add-to-hosts gap as conditional developer workflow; validate exact site name and host ownership and require explicit privileged host-file authorization and a separately qualified safe execution path. No automatic sudo, unsafe shell interpolation or host-file mutation in site creation.

Negative/edge cases: Existing name or invalid path; failed database connection; cancelled destructive command leaves both sites untouched; password never logged. Additional explicit edge/negative acceptance: RF-P02-C013: Duplicate name, unsupported DB, canceled confirmation, partial creation → No unsafe overwrite or assumed success; partial state explicit; no password in output RF-P02-C046: Shell metacharacter, remote mismatch, existing/conflicting mapping or privilege denied → Reject unsupported action without mutation; no unqualified upstream shell forwarding

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C18 discovery/native site actions and C16 admission; C01 owns selected context, not the Bench default. A captured intent identifies host, canonical Bench root, site key, capability snapshot, requested DB type, optional app IDs, explicitly requested default/selection choices, confirmation and observed revision. Preview validates a single site name using the qualified native grammar plus canonical containment in that Bench's sites directory (reject separators, traversal, shell metacharacters, existing path, ambiguous symlink and unknown capability); use argv/native qualified adapter rather than interpolated shell. A new site is displayed as created only after successful native command AND independent rediscovery of exact site; missing discovery or partial directory/DB/app result is indeterminate/partial, not success. Preserve editor selection and CLI default unless explicitly requested and independently verified; optional install is a reviewed distinct effect under F004, not implicit. Password input is request-local or qualified secret transport only, never command display, output, history or telemetry; no unqualified secret transport. Drop requires fresh exact disposable target confirmation, rediscovery and identity check; no broad wildcard, force, automatic backup deletion or rollback. Cancellation before dispatch means no effects; after possible dispatch reconcile independently, retain lease to actual exit. Existing native add-to-hosts evidence uses shell interpolation and sudo; separate preview of exact site/host mapping only, no automatic sudo/host mutation. Conflicting/existing mapping, remote mismatch or denied privilege blocks; qualified least-scope host mapping is separately explicitly authorized; no claimed support merely from upstream command presence.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 14 parents; 20 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Site Management. No new effect authority.

### UI layout and interaction implementation — New/drop site and host-mapping previews

```text
New Site — captured host / Bench
  Site name [demo.local]       Backend [qualified choice]
  Optional app installation [separate choice]
  Editor selection [separate choice]  CLI default [separate choice]
  Review exact target, capability and intended effects
  [Back] [Cancel] [Confirm]
```
Use native input/QuickPick/confirmation. Validate single site name and absent authorized destination before enabling confirm; do not infer supported options. Revalidate at dispatch and report independently discovered creation, partial/unknown or failure. Drop requires separate fresh exact disposable-target confirmation. Host mapping is independently authorized and never implicit sudo. Never include credentials in preview text, logs or persisted draft.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/commands/bench_ui.ts`, `typescript/src/views/apps_webview.ts`, `typescript/test/benchEffects.test.ts`. No new source path is authorized.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F001 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F001 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F001 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F001 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F001 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F001 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F001 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F001` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F002 -->

## 30 — I-F002: Developer Mode

Prerequisite: I-F001. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 24 |


### RINT-01 — mode control activation

Contribute/register `frappe-vscode.setDeveloperMode` and `frappe-vscode.setMaintenanceMode` at F002; native preview collects desired boolean and captured site/provenance, C18 bench_ui delegates C16 qualified adapter; never raw config dump, global config or checkbox-only success. Current observation distinct from requested value. No raw arguments from renderer or external command; validate actual context and refresh independently. F010 uses same handler and observed state. Test actual registered invocation and stale/denied branch before dispatch.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F002 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for setDeveloperMode, setMaintenanceMode; no other manifest changes |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 13 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

**Feature F002 — Developer Mode**

Existing status: PENDING. Existing source evidence: typescript/src/extension.ts: site selection and updateActiveSiteUI only; package.json command inventory.

Gap to close (verify actual checkout): No developer_mode toggle or set-config command.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Read effective developer_mode and toggle on the selected site; refresh displayed value from actual configuration. Additive r0.1.1 requirements: RF-P02-C045: Expose observed developer/maintenance mode and redacted scoped configuration inspection; permit only qualified explicit site-level mode changes through existing developer operations. Raw show-config output may contain secrets and must not be displayed, logged or retained unredacted. No generic global configuration editor.

Negative/edge cases: Inherited versus site override; invalid JSON; no permission; switching sites during toggle cannot redirect effect. Additional explicit edge/negative acceptance: RF-P02-C045: Inherited value, unsupported mode command, wrong site/global scope, denied permission → No raw config disclosure, global change or unrelated site mutation

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use C18 read projection and C16 guarded site-only mode effect. Distinguish observed effective mode, explicit site override and observed inherited provenance; absent/unparseable values are unknown unless qualified merge/default proves them. Never infer state from toggling a checkbox or raw command exit. Preview exact desired value for developer_mode or maintenance_mode, current site and provenance; no global config edit or generic config API. Qualify native set-config parsing/value and maintenance capability before dispatch; reject malformed config, stale state, denied permission, unsupported capability and global scope. Read only the mode values and explicitly allowed nonsecret config projection; unrecognized nested fields or unexpected output omitted; never forward raw show-config to terminal, webview, telemetry, logs or durable cache. Redact before any retention; if qualified acquisition cannot ensure that, withhold config projection. Re-observe scoped effective value and actual status; failure/timeout/partial must not be displayed as success. Switch to another site changes projection generation only; captured in-flight effect stays on old site and its late response cannot overwrite new site's mode. No default/site selection mutation from mode toggling.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 11 parents; 13 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Developer Mode. No new effect authority.

### UI layout and interaction implementation — Scoped mode controls

Show observed effective developer and maintenance mode, with explicit site override/inherited/unknown provenance. The native choice to change a mode opens a captured site-only preview of current and desired value; no optimistic checkbox mutation. Disable global edits and unknown capability. After qualified dispatch, observe effective state; expose stale, partial and unknown separately.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F002 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F002 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F002 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F002 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F002 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F002 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F002 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F002` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F003 -->

## 31 — I-F003: Server Control

Prerequisite: I-F002. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 25 |


### RINT-01 — server control activation

Contribute/register `frappe-vscode.benchStart`, `frappe-vscode.benchStop`, `frappe-vscode.benchRestart` distinct from existing `frappe-vscode.restart` language-server command; C18 native command preview and C16 process owner. No generic kill by PID/port/name; exact verified owned group, state/readiness observation, actual-exit stop and fresh start authorization. Dashboard later delegates same owner. Register once, no launch on activation or reconnect. Host test command ID exact, repeated activation no duplicate process or listener, stale/cancel/port conflict no unowned kill. Actual native capability remains qualification.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F003 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for benchStart, benchStop, benchRestart; no other manifest changes |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 16 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

**Feature F003 — Server Control**

Existing status: PENDING. Existing source evidence: typescript/src/extension.ts: registered maintenance handlers do not include start/restart; restart command restarts language server.

Gap to close (verify actual checkout): No bench start or bench restart command.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Start dev processes, display their lifecycle, stop only owned process, restart using qualified capability.

Negative/edge cases: Port occupied; repeated start; external process not owned; process exits or disconnects; production restart blocked or separately authorized.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse B01 captured host/root and C16 effect gateway with C18 native task/status projection. Server control means Bench development process group, not language-server restart. Require qualified development profile and start capability; production restart is blocked unless separately authorized and qualified, not implied by development restart. Preview exact host/root, process operation and impacted sites; validate current trust, capability and conflict lease at dispatch. Model starting, running (positive observed owned identity/readiness), stopping, exited, failed, disconnected/unknown and indeterminate after possible dispatch. Command launch or terminal existence alone is not readiness. Use qualified group identity including host, process start identity and owned descendants; stop only provably owned group, not a matching PID/name/port or user terminal. B15 limits four managed groups host-wide and one start/watch group per Bench; no duplicate start or unsafe attach. Port conflict reports occupied/unknown without killing the occupant. Restart is separately explicit stop then start only after actual owned exit and fresh capability/target checks; no start after unsuccessful stop, no auto restart on disconnect. B30 drain denies new work, retains resources until actual exit, no unowned kill. Route bounded redacted output through existing task/terminal ownership, no parallel process tracker. Observe external groups read-only; show source of state and generation; current selection change never retargets an existing process.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 9 parents; 16 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Server Control. No new effect authority.

### UI layout and interaction implementation — Bench process controls

Use the existing command/terminal owners. Show Starting, Running (observed owned group/readiness), Stopping, Exited, Failed or Disconnected/Unknown distinctly. A matching external process is observation-only; its stop control is disabled. Preview exact Bench and affected sites before Start/Stop/Restart; restart waits for actual owned exit and fresh admission. A port collision is not permission to kill a process. The panel at checkpoint 35 delegates these controls, not another supervisor.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F003 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F003 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F003 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F003 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F003 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F003 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F003 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F003` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F004 -->

## 32 — I-F004: App Management

Prerequisite: I-F003. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 28 |


### RINT-01 — app management activation

Contribute/register `frappe-vscode.newApp`, `frappe-vscode.fetchApp`, `frappe-vscode.installApp`, `frappe-vscode.uninstallApp` for approved distinct operations only. F004 owns native creation with minimal explicit typed metadata/absent-path preview and confirmation through C18/C16; F014 enhances the same command with its wizard, never duplicates the native creation adapter. Native explicit preview with exact repository and selected site, independent observation, no implicit install/delete or standalone repository deletion. C18 bench_ui and C16 actual effect adapter share F001/F014 create prerequisites. Existing UI app row uses host-qualified bounded key not label or renderer path; no guessed branch/URL/secret. Host tests actual handler and exact target, partial failure no automatic retry/delete; F010 later delegates same action. Unqualified operation disabled, not generic terminal fallback.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F004 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for newApp, fetchApp, installApp, uninstallApp; no other manifest changes |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 16 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Local app summary query and independent site install observation; no full nested app DTO. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F004 — App Management**

Existing status: PENDING. Existing source evidence: typescript/src/extension.ts, typescript/src/commands/bench_commands.ts: app discovery/selection, not creation or install/uninstall.

Gap to close (verify actual checkout): No app management commands registered.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Create app, install it on selected site, then uninstall in disposable fixture; refresh available and installed lists independently. Additive r0.1.1 requirements: RF-P02-C016: Show local repository presence, observed version/branch, site-installed status separately; review remote URL/branch before fetch, app install/uninstall separately confirmed, include actual post-operation discovery.

Negative/edge cases: App exists but not installed; dependencies missing; uninstall confirmation cancelled; partial installation; git worktree protected. Additional explicit edge/negative acceptance: RF-P02-C016: Malformed URL, unavailable branch, missing dependency, partial install → No implicit network/install or fabricated state; preserve other site/worktree

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse B01 scope and F014 wizard (separate UX ownership), C18 projection and C16 effect authority. Keep three facts independent: canonical local repository presence/version/branch (dirty/detached/unknown explicit), observed installed-app list for each captured site, and native operation outcome. Empty/malformed/unavailable installed-app JSON without qualified complete success is unknown, not proof of absence. Preview create/fetch against exact Bench, validated app identifier/path, explicitly selected remote URL/branch and dependencies; network fetch is separate from install and requires review, no credentials in displayed URL or history. No destructive overwrite, implicit checkout/reset, broad git cleanup or implicit fetch/install based on suggestion; protect dirty worktree. F014 owns wizard form, F004 owns native app lifecycle. Validate dependency/capability and conflict domain before site install/uninstall, fresh distinct confirmation per operation, uninstall impact explicitly shown, no force or implicit removal of source repository. Verify independent repo discovery after create/fetch and per-site installed status after install/uninstall; unsuccessful exit or incomplete observation is failure/partial/indeterminate, not success. No rollback/retry of unknown effects; refresh other-site state independently, never infer it from selected site. Respect B14 (four finite host effects, one mutation per Bench conflict domain), B16/B19 output and credentials, B30 actual exit. Version/branch and native command options require installed qualification.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 12 parents; 16 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. App Management. No new effect authority.

### UI layout and interaction implementation — Application lifecycle presentation

```text
App               Local repository     Selected site installed
ERPNext           Present / version    Installed (observed)
custom_sales      Present / dirty      Unknown (not observed)
[Fetch/Create…] [Install…] [Uninstall…] [Open source]
```
Repository presence/version and per-site installation are independent observations, with unknown and unavailable not represented as empty. Native choices open the exact reviewed effects with dependency and dirty-path checks. Uninstall is not repository deletion. No action on row selection; refresh actual repository and site state after dispatch.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F004 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F004 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F004 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F004 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F004 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F004 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F004 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F004` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F006 -->

## 33 — I-F006: Maintenance & Build

Prerequisite: I-F004. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 48 |


### RINT-01 — maintenance/build registration

Retain `frappe-vscode.benchMigrate`, `benchBuild`, `benchClearCache` exact IDs, migrate their actual inline handlers to C18 bench_ui + C16 effect owner. Add `frappe-vscode.benchWatch`, `benchClearWebsiteCache`, `benchReloadDoc`, `benchExportFixtures` only at F006 for approved qualified distinct recipes. Typed current app/site/registered target, no arbitrary recipe/command strings, no auto cascade or success from exit alone. Watch delegated F003 owned group, fixture changed-file review exact. F013 advisory review later and F010 both use same owner, no repeated dispatch. Actual command/manifest registration and wrong context/unsupported/failed prerequisite tests, native recipe qualification remains.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F006 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for benchMigrate, benchBuild, benchClearCache, benchWatch, benchClearWebsiteCache, benchReloadDoc, benchExportFixtures; no other manifest changes |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Bind only current owned action or observation in existing Apps/Dashboard projection when available; no early Dashboard creation |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 29 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

**Feature F006 — Maintenance & Build**

Existing status: PARTIAL. Existing source evidence: typescript/src/extension.ts: benchMigrate, benchBuild, benchClearCache; runBenchTerminalCommand.

Gap to close (verify actual checkout): migrate, build --app and clear-cache present; watch and export-fixtures absent as commands. Fixture snippet generation is not an export.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Run migrate, cache, build, watch and fixture export with correct bench/site/app arguments and status. Additive r0.1.1 requirements: RF-P02-C017: Search capability-qualified Bench commands; reuse native tasks and terminal; progress/cancel; bounded redacted command history; repeating a recipe captures target and fresh effect authorization; do not chain effects on failure. RF-P02-C018: Source patch phase/identity and dependency links, revision impact and migration checklist with backup link; authorized per-site patch history distinct from source; explicit migrate; no generic dry-run or auto-rerun. RF-P02-C037: Preview registered filters/app owner, explicit qualified export and changed-file review with revision/conflict checks; compare source/live only through F069, separate import/migrate; no live write/sync UI. RF-P02-C043: Include version-qualified migrate, reload-doc/reload-doctype, clear-cache, clear-website-cache, app-specific build, watch and export-fixtures as developer maintenance operations. Reload is a schema-changing effect, not a read-only inspector action; capture exactly one authorized site or app as appropriate and verify outcome. No force or auto-reload/migrate.

Negative/edge cases: Missing app; patch failure; long-running watch cancellation; concurrent operation; no auto-skip failing patches. Additional explicit edge/negative acceptance: RF-P02-C017: Unknown command, special argument, cancellation, failed step, secret in output → Reject or stop safely; no unauthorized command chain or leaked secret RF-P02-C018: Dynamic patch identity, stale history, partial migration or skipped patch → Unknown or failure explicit; no automatic rerun, no success assumption RF-P02-C037: Dirty target, unsupported filter or stale revision → No overwrite/import/migrate or hidden sync; report conflict RF-P02-C043: Unsupported command, ambiguous app, wrong site, failed reload/build or canceled watch → No effect on wrong target, no automatic force/retry; partial outcome explicit

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C16/C18, B01 scope, RF-P02-C017/C018/C037/C043, A01–A02 shared patch grammar and A05 fixture config. Search a capability-qualified recipe list, not an arbitrary shell command input. Each recipe step carries exact host/Bench, one authorized site or app as appropriate, typed validated arguments, fresh intent/confirmation and capability observation. Preview has no effects. Migrate, reload-doc/reload-doctype, clear-cache, clear-website-cache are scoped site effects; build selected app and watch target qualified Bench/app scope; export-fixtures captures site and registered app owner. Never infer exact installed flags from upstream presence, no generic dry-run, force, skip-failing, auto-migrate, auto-reload, auto-rerun or hidden import/sync. A recipe sequence cannot start a next step on failed, cancelled or indeterminate prerequisite; repeating captures new target and authorization. Migration checklist links source registration/phase/suffix identity and authorized observed site history separately, revision impact and F075 backup link; unknown history is not pending proof. Reuse P11/A02 parser (legacy, INI, inline and suffix); dynamic identity/stale history explicitly unknown. Reload is schema-changing effect, not inspector read. F006 export preview shows exact registered filters, app owner and expected target set; A05 draft placeholders not export-ready. Reject unsupported filters, dirty/conflicting target or stale revisions, verify actual changed files/diff and independent effect outcome; if qualified native command cannot protect expected scope, withhold operation. F069 alone owns source/live compare, no writeback. Watch uses B15 persistent group, cancellation waits actual exit; finite effects B14 conflict/limits. Verify operation-specific outcome by independent observation (e.g. migration history/schema, cache witness, asset artifact, export diff); if no qualified oracle available, report outcome unverified rather than success. B16 drains bounded output with omission counts, B19 redaction, bounded history, B30 lifetime; no assumed rollback. F013 nudges and F072 scheduler helper do not execute automatically.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 19 parents; 29 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Maintenance & Build. No new effect authority.

### UI layout and interaction implementation — Maintenance recipe preview

Native recipe selection distinguishes site-scoped migrate/reload/cache and app/Bench-scoped build/watch; fixture export shows selected app, filters and reviewed destinations. The review lists prerequisites, exact target and effects. Selecting or canceling it performs nothing. Unsupported/ambiguous operations are disabled with reason. Failed or indeterminate prerequisite prevents following steps; independently reconcile changed files and patch/site history rather than claiming success from command exit.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F006 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F006 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F006 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F006 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F006 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F006` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F007 -->

## 34 — I-F007: Interactive Console

Prerequisite: I-F006. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 25 |


### RINT-01 — console activation

Keep existing `frappe-vscode.benchConsole` exact ID, bind actual handler to C16 guarded captured site/host, add `frappe-vscode.benchDatabaseConsole` only as qualified backend-specific explicit console entry. User-owned interactive terminal not controlled process; arbitrary effects, no automated SQL/Python input, no retarget on site switch. Console open is not verified connection. Same Dashboard action later. Native shell adapter must prove qualified safe dispatch; test actual registration/preview and unsupported context no terminal.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F007 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for benchConsole, benchDatabaseConsole; no other manifest changes |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Bind only current owned action or observation in existing Apps/Dashboard projection when available; no early Dashboard creation |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 14 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

**Feature F007 — Interactive Console**

Existing status: COMPLETED. Existing source evidence: typescript/src/extension.ts: benchConsole selects active site and dispatches --site SITE console.

Gap to close (verify actual checkout): Requested integrated terminal entry point exists. Runtime bench console not verified.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Open integrated console against captured site, display target and terminal reuse semantics. Additive r0.1.1 requirements: RF-P02-C044: Offer qualified native terminal entrypoints for site Python console and database console (backend capability aware); display captured host/site and distinguish interactive arbitrary-effect session from read-only inspection. Do not prefill secrets or execute SQL/Python automatically; terminal closure and reuse explicit.

Negative/edge cases: No site; special characters; stale selection; remote host mismatch; user closes terminal; untrusted workspace. Additional explicit edge/negative acceptance: RF-P02-C044: Untrusted workspace, unsupported backend, stale context or remote disconnect → No launch/fallback on wrong host; clearly explain failure

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C18 native terminal and C16 launch authorization, with B01 captured site/host and F009 capability observation. Offer separately qualified native Python console and backend-appropriate database console (not hard-coded MariaDB fallback). The entrypoint is an interactive arbitrary-effect session, not read-only workbench; review actual target and trust before launch. No extra arbitrary args, automatic Python/SQL, prefilled secrets, credential-bearing command strings or captured console contents. Typed validated launch intent; qualified native terminal adapter or deny if exact argv/secret transport unavailable. Existing same-target terminal may be revealed only by explicit user choice and verified identity; closed, different target, stale context, unknown owner or remote mismatch never reused. Switching site does not redirect existing terminal. User-owned external terminal not terminated by extension; extension-owned launch follows C16/B30 and actual exit; terminal closure explicit, no automatic re-open. Distinguish launch acknowledgement from successful native session connection; unsupported backend, absent site, untrusted workspace and disconnect report unavailable, never local fallback. B19 no durable secrets or telemetry. No duplicate notebook/query UI.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 11 parents; 14 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Interactive Console. No new effect authority.

### UI layout and interaction implementation — Interactive console

Select qualified Python/database console kind and the exact captured site, then explicitly launch a native terminal. Treat arbitrary interactive code as a potential effect. Keep actual terminal ownership and outcome separate from selection; opening a terminal does not imply successful connection. No hidden statements or automatic input; site switch cannot redirect a running terminal.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F007 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F007 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F007 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_terminal_core.ts | scoped MODIFY / retain if already sufficient | C16 | F007 only: owned terminal/session boundary only; never interpolate user shell text. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F007 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F007 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F007` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F010 -->

## 35 — I-F010: Bench Control Panel

Prerequisite: I-F007. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 29 |


### RINT-01 — activate the actual Bench Dashboard

Reuse `frappe_apps` existing registered webview for Bench control summary plus native QuickPick/status/terminal, not a second process/health service or whole nested catalogue. Add `frappe-vscode.showBenchDashboard` contribution + exact handler at this checkpoint only; reveal/focus existing view using qualified VS Code view action, or native presentation if host capability requires the approved native-first UI. Prove exact registered view and command in installed host; never infer activation from manifest. Page state uses C18 independent selected context, repository/install observations, process ownership, health and mode. Dashboard controls invoke the corresponding existing owner handler through shared RINT-01 C20 token/intent guard and C16, not duplicated subprocesses. Start/stop/restart F003, migrate/build/cache F006, console F007, mode F002, app F004, health F009, switch F011, site F001 already owned. F004 basic approved app creation is already available; the enhanced New App Wizard F014, recovery F075, Desk F016, persistent logs F065 and Inspector F063 are unavailable with reason until their owner qualifies; at each later owner bind only its own action, then reverify dashboard integration. F065 logs not required before its checkpoint; current finite terminal output allowed. F013 advisory only. Preserve the existing wireframe. One operation per actual confirmed click, no stale intent retarget after site switch. Do not register unimplemented commands or mark complete based on HTML rendering alone.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F010 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for showBenchDashboard; no other manifest changes |
| `typescript/src/tree_view_helper.ts` | C02/C18 | Current bounded Dashboard context projection, no full tree |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F010-01** — `typescript/test/benchEffects.test.ts` / `RINT-F010-01`. Fixture: Activate actual Dashboard command and existing Apps provider; use RB03 g1/e1, selected A/B, click each currently owned action and later-owned unavailable action Expected: Actual registered view reachable; one owner command per allowed confirmed click; later controls disabled with reason; process/repo/site/health independent; no duplicate effect service or stale retarget. Command: `node --test --test-name-pattern="^RINT-F010-01$" typescript/test/benchEffects.test.ts`.

Bind all 14 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Dashboard obtains current app/site/count/health summary and explicit qualified page, not cached full tree; preserve wireframe. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F010 — Bench Control Panel**

Existing status: PENDING. Existing source evidence: typescript/src/extension.ts: maintenance terminal commands; typescript/src/views/log_streamer.ts: FrappeLogStreamer.

Gap to close (verify actual checkout): Log stream and maintenance terminals are not integrated process lifecycle controls for start/stop/restart.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Display owned process status and scoped actions; stream bounded output and reflect exit. Additive r0.1.1 requirements: RF-P02-C015: Native-first Bench/site selector, site status with developer mode, observed version/health, separate available and installed app views, contextual start/stop/restart, migrate, Desk, console, backup and health entrypoints. No duplicate Desk administration. RF-P02-C033: Use native tree, status, QuickPick, Testing and terminal for routine operations; rich focused detail for schema/hook/graph/diff; consistent breadcrumbs, searchable/filterable accessible tables, lazy paging, theme tokens, loading/empty/partial/error, focus, CSP, stale response protection and teardown.

Negative/edge cases: Repeated refresh; external service ownership; mixed statuses; log storm; container disconnect. Additional explicit edge/negative acceptance: RF-P02-C015: Offline source, unknown capability, disconnected remote or stale status → Unknown rather than false healthy; disabled/explained actions; no implicit effects RF-P02-C033: Malicious data, out-of-order responses, large inventory, disposal → Escaped bounded data, no stale update or retained obsolete state

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse B01 and B02 C18 native panel projection, C16 authorization and C01/C02 context/currentness. No second process, health, app, site or log owner. Each row is keyed by canonical host/Bench and optional captured site, with observation generation/time, completeness and provenance; show independently observed process ownership, repository availability and per-site installation, developer mode, version and health. Source-only/offline, unsupported, denied, stale, loading, empty, partial, error and disconnected states remain distinct; unknown never healthy. Start/stop/restart delegate F003; migrate/cache/build F006; console F007; health F009; switch F011; Desk F016; recovery F075. Preview/navigation has no effect, each effect follows fresh B01/B02 target/authorization, no stale click retargeting. Native tree/status/QuickPick/terminal first; focused rich detail delegates existing inspector/graph only. Native site→app→DocType navigation, keyboard focus, light/dark/high contrast, theme tokens, search/paging, error/partial state, escaped text and qualified links; if rich detail used, existing CSP and typed message/epoch guards. Repeated refresh coalesces replaceable reads, latest generation wins, hidden/disposed releases projections and subscriptions; no independent repeated probing, no cancellation of unrelated effects. Persistent output delegates F065/C22 B17 (until its owner phase, existing qualified native terminal), finite effect output B16, paging B06, view limits B08/B09 if used, B21 static projection, B30 actual-exit ownership. No generic Desk administration or new webview required.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 14 parents; 14 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Bench Control Panel. No new effect authority.

### UI layout and interaction implementation — Bench Management / Control Panel

**Layout reconstruction of the approved native-first panel (F010).** This is the logical grouping of controls, not a requirement to create another webview. The frozen Apps provider currently renders a filter, All/DocTypes/Reports/Hooks tabs and Collapse All; preserve working navigation and use its existing admitted presentation owner if rich detail is necessary. Do not replace native controls just to match a drawing.

```text
FRAPPE BENCH                                     [Refresh]
Host: remote-A  /  Bench: alpha        Site: a.example.test ▾
Editor context: A          CLI default: A (separately observed)
Observation: current generation / observed time / coverage

DEVELOPMENT PROCESSES
Owned development group    Running     [Start] [Stop] [Restart]
External group              Observed    Stop unavailable (not owned)
[Open native output / logs]   [Health check]

SITE MANAGEMENT (selected A)
Developer mode: inherited/observed     [Review change…]
Maintenance mode: unknown              [Review change…]
[New site…] [Drop site…] [Backup…] [Restore/Clone…]
[Migrate…] [Cache…] [Reload…] [Console…] [Open Desk…]

APPS                     Repository / version     Installed on A
  frappe                 present / observed       yes
  erpnext                present / observed       yes
  custom_sales           dirty / unknown          unknown
  [New app…] [Fetch…] [Install…] [Uninstall…] [Build/Watch…]
  ▸ Modules ▸ DocTypes ▸ Inspect (focused existing Inspector)

HEALTH                   observed / unknown / stale / denied
  Interpreter | Bench | DB | Redis | Workers | Scheduler | Assets
  [Review guidance…]      (no automatic repair)

STATUS / OUTPUT  actual captured operation, progress and terminal result
  Open native qualified terminal now; structured log owner only at F065.
```

- Header carries canonical host/root and selected site; every row carries independent observation generation/time, coverage and provenance. The examples above are synthetic, not actual Bench state. Never display an unavailable installation list as all uninstalled or a stale health result as healthy.
- Render native tree/status/QuickPick/terminal first. Map each control to F003, F006, F007, F009, F011, F016, F075 or F004 as appropriate. Features scheduled later (F014/F075/F016/F015/F063/F065) stay unavailable or delegate already qualified existing behavior until their owning checkpoint is complete; checkpoint 35 must not implement them early. There is no second process/health/app/site/log owner. Site→app→DocType delegates the existing qualified tree and eventual Inspector.
- Separate refresh, selection, navigation and preview from effect dispatch. Each effect retains captured host/Bench/site and actual intent; explicit confirmation and fresh admission precede dispatch. Disable actions for unknown capability, wrong site, denied trust or busy conflict; show why. An external process never receives owned Stop. Log coloring uses observed severity plus text, not inferred severity or a new streaming owner. Before F065 use qualified native terminal/output; after F065 reuse its bounded read-only stream.
- Coalesce replaceable reads, reject old generation, retain focus and same-context filtering only. Native keyboard navigation, theme/high contrast, loading/empty/partial/error/denied/disconnected status and safe accessible labels are required. No hidden refresh probe loops, raw config or secrets. B06/B08–10/B15–17/B21/B30 apply at their original scopes.

```mermaid
flowchart TD
    A[Selected host Bench and editor site] --> P[Native Bench projection]
    P --> S[Independent process and health observations]
    P --> R[Repository and site installation observations]
    P --> N[Tree and explicit source navigation]
    P --> E[Explicit effect preview]
    E --> G{Current qualified authorized intent}
    G -->|No| X[Unavailable or rejected with reason]
    G -->|Yes| O[Existing owning operation]
    O --> V[Independent observed outcome]
    V --> P
```

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/apps_webview.ts`, `typescript/src/common/status.ts`, `typescript/src/commands/bench_ui.ts`, `typescript/test/benchEffects.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB03-F010-01` | Local alpha: g1 owned/running, e1 external, A installed erp, B lacks erp, DB health unknown | Independent process, repo, site and health fields; external stop disabled; no effect |
| `RB03-F010-02` | Select local alpha then beta; display developer mode inherited vs explicit 0 and observed apps/version/health | Exact site identity and independent available/installed lists; only qualified actions enabled |
| `RB03-F010-04` | Offline source, unknown capability, disconnected container, stale prior healthy observation (independent variants) | Unknown/stale reason, no false healthy or mutation, disable affected links; static browsing preserved if authorized |
| `RB03-F010-05` | Two refresh requests, generation 2 completes before generation 1 | Generation 2 retained; stale response discarded, no second listener or probe loop |
| `RB03-F010-08` | Keyboard-only site to app to DocType navigation; light/dark/high contrast; focus after refresh | Native selectors and accessible labels, correct context, consistent focus; delegate focused inspector, not duplicate view |
| `RB03-F010-09` | Loading then empty, error then partial; retry clicked explicitly | Distinct states, no synthetic health, actionable retry and stable focus |
| `RB03-F010-14` | Qualified disposable two-site Bench, observe independent CLI state, start and stop via panel, switch site | Observed state equals independent witnesses; exact owned process exits, other site unaffected |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F010 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F010 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F010 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F010 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F010 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F010 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F010` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F013 -->

## 36 — I-F013: Smart Cache & Build Nudges

Prerequisite: I-F010. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 24 |


### RINT-01 — advisory nudge registration

Reuse existing extension watcher/save lifecycle; register only owner-scoped native advisory save handler and dispose with actual session. No automatic action or separate background watcher. Review calls existing F006 qualified recipe preview and requires fresh confirmation; dismiss affects only advisory state, not index invalidation. No new command contribution required; native action callback same captured intent, no stale replay. Test actual subscription once across restart/deactivate, unsaved or ambiguous role no dispatch, switch site old nudge denied.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F013 existing handler binding / owned registration and disposal; no unrelated activation change |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 14 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

**Feature F013 — Smart Cache & Build Nudges**

Existing status: PENDING. Existing source evidence: typescript/src/extension.ts, python/lsp_server.py: save/index handling and explicit maintenance commands.

Gap to close (verify actual checkout): No path-specific save nudges for migrate/cache, website cache, asset build/watch. Diagnostic invalidation is separate.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Suggest appropriate cache/build/migrate action by saved-file role; aggregate duplicate prompts.

Negative/edge cases: Rapid saves; build watcher running; unknown file; deleted file; auto-execution disabled by default.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Advisory-only projection under C18, consuming existing authorized saved-file role, app/Bench/site identity, revision and dependency observations; reuse A01/A02 patch identity and A05 fixture roles. Save event does not authorize effect. Candidate role-to-recipe projection: proven schema JSON → migrate/reload review; hooks → cache/migrate review; registered patches → migration checklist; website template → website cache review; public build asset → app build/watch review; fixture declarations/files → registered fixture/migration review. These are suggestions conditional on actual qualified capability, not proof of mandatory operation or safe migration; ambiguous role or incomplete scope produces unknown/no actionable recipe. Known matching owned active watch suppresses redundant build suggestion only; external/unknown watcher cannot prove outcome. Added/deleted/renamed path changes use proven old/new identity, not fabricated save; unsaved overlays no save prompt; dirty/untracked saved roles only with explicit uncertainty. Coalesce by canonical context, recipe and current source revision group, maintain latest relevant evidence, distinguish sites/apps, respect existing host bounds and cancellation without new timers or numerical budgets. Explicit dismiss or review only; review delegates F006 current target preview with fresh confirmation and no stale implicit execution. No auto-execution in this slice, no hidden retry/queue, no automatic cache/migrate/build/export. P19/CRC index and validation invalidation remains independent even if nudge dismissed. B01 context, B02 F006 and F003 watch, B20 pending bounds where applicable, B21 projection and B30 cleanup remain controlling.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 10 parents; 14 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Smart Cache & Build Nudges. No new effect authority.

### UI layout and interaction implementation — Advisory save nudges

Use native notification or existing panel/status indication: show affected app/site, proven saved-file role and suggested qualified recipe, with Review and Dismiss. Review opens F006 preview; dismiss never suppresses actual index/diagnostic invalidation. No effects on save; coalesce repeated role/context/revision suggestions and suppress redundant build only with matching proven owned watch.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F013 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F013 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F013 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F013 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/extension.ts | scoped MODIFY / retain if already sufficient | C01 | F013 only: exact feature registration or watcher dispatch; preserve shared lifecycle and unrelated commands. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F013 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F013 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F013` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F014 -->

## 37 — I-F014: New App Wizard

Prerequisite: I-F013. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 23 |


### RINT-01 — New App Wizard activation

Extend the existing F004 `frappe-vscode.newApp` handler with the F014 native typed wizard in bench_ui; retain exactly one command contribution/registration, C16 delegates F004 lifecycle and qualified native create adapter. Draft/back/cancel/preview no effect; confirm exact absent path/app metadata, one dispatch, independent repository receipt, optional site install separately authorized by F004. Do not auto-install/open on uncertain result; no hidden site switch. Connect F010 Dashboard action only here and preserve native-first wizard wireframe; test actual command registration and repeated confirmation/cancel/partial result, no duplicate new-app implementation.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F014 existing handler binding / owned registration and disposal; no unrelated activation change |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Bind only current owned action or observation in existing Apps/Dashboard projection when available; no early Dashboard creation |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F014-JOIN** — `typescript/test/benchEffects.test.ts` / `RINT-F014-JOIN`. Fixture: Existing F010 dashboard + F014 newApp wizard Expected: Dashboard opens exact actual wizard once; separate optional install, cancellation no effect. Command: `node --test --test-name-pattern="^RINT-F014-JOIN$" typescript/test/benchEffects.test.ts`.

Bind all 13 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Pick app/site from bounded summaries, exact identity and guarded preview; no full catalogue. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F014 — New App Wizard**

Existing status: PENDING. Existing source evidence: typescript/src/commands/scaffold_commands.ts: newPatchCommand and newWhitelistedApiCommand are different wizards.

Gap to close (verify actual checkout): No new-app wizard with installation and workspace opening.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Collect app metadata and validate preview; scaffold new app through supported Bench capability, optional separate install.

Negative/edge cases: Name collision; canceled interactive input; failed git setup; unsupported option; existing worktree preserved.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Native wizard projection under C18 delegates actual app creation and independent repository discovery to F004/C16; B01 captures host/root, current trust and capability. Collect typed app identifier and capability-supported metadata (title, description, publisher, contact, license where supported), no arbitrary shell/extra args, no guessing native options. Draft/back/cancel and preview are effect-free; validate canonical absent destination including host filesystem collision/case/symlink semantics, supported metadata and worktree safety; review exact scope and separately confirm. Qualified native new-app adapter only (including interactive input if safely supported); unsupported or unknown capability disables create. No credentials in strings/history, no auto cleanup of partial app or overwrite. Revalidate at dispatch; B14 conflict admission, B16/B19 redacted bounded output, B30 actual exit. Independent discovery must prove actual repo and metadata; failed git setup/partial artifacts report observed partial outcome, cancel/disconnect after possible mutation indeterminate pending reconciliation. No install/open on uncertain creation. Optional site install is F004 distinct authorization and independent site observation; optional native reveal/open workspace targets verified app path, separate choice, no implicit context switch or install. Existing app worktree and other sites preserved.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 9 parents; 13 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. New App Wizard. No new effect authority.

### UI layout and interaction implementation — New App Wizard

```text
New App — target host / Bench
  1. App identifier and supported metadata
  2. Review absent destination, app identity and native capability
  3. Confirm creation (or Back / Cancel)
  4. Observed repository outcome
     [Open verified path…] [Review site installation…] (optional)
```
Use native wizard choices; metadata fields title/description/publisher/contact/license only if supported by actual adapter. Draft/back/cancel are effect-free. Show invalid names, existing path, unsupported metadata, partial creation or failed git initialization distinctly. Do not open/install on uncertain creation. Optional install is independently authorized F004. Restore keyboard focus on cancel.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/commands/bench_ui.ts`, `typescript/test/benchEffects.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB03-F014-01` | Draft lab_new, title Lab New, publisher Example, description Synthetic, email owner@example.invalid, license MIT on local root | Typed draft and supported metadata preview; no commands or writes; actual fields capability-qualified |
| `RB03-F014-06` | Invalid app identifier ../x, semicolon token, malformed metadata; unsupported or unknown license option | Reject invalid/unsupported input; no command concatenation; no guessed flags |
| `RB03-F014-07` | Cancel wizard before confirmation or cancel interactive native input before mutation | No launch before confirmation; if confirmed process launched, classify from independent observation, never assume no change |
| `RB03-F014-08` | Native creation succeeds partly but git initialization fails | Partial observed path reported; no implicit cleanup/retry/install/open; original worktree preserved |
| `RB03-F014-11` | Native wizard keyboard navigation, back and edit metadata, loading/error/unsupported states | Preview updates, final exact intent visible; unsupported disabled with reason, focus restored on cancel |
| `RB03-F014-13` | Qualified disposable Bench, create app, observe metadata and repo, decline install; second case explicitly install A | Actual native artifacts and installed apps match separate authorizations, no unrelated worktree mutation |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F014 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F014 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F014 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F014 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F014 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F014 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F014 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F014` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F075 -->

## 38 — I-F075: Site backup, restore and clone

Prerequisite: I-F014. Components: C18 C01 C02 C05 C16.  Resource budgets: B01 B02 B03 B06 B08 B10 B14 B15 B16 B19 B20 B21 B22 B23 B24 B25 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 33 |


### RINT-01 — recovery activation

Contribute/register `frappe-vscode.backupSite`, `frappe-vscode.restoreSite`, `frappe-vscode.cloneSite` at F075 and connect same Dashboard action through C18 bench_ui/C16, no separate backup owner. Captured artifact/source/target identity, exact compatibility/capacity/member receipt, independent verified disposable target and distinct authorization; backup success not proof of restore. No raw archive path from renderer, no default force/automatic cleanup or retry. Actual registered handler and dashboard buttons reuse exact scope; unavailable/denied no command. Rejoin F010 UI and RB03 F075 scenarios, native recovery proof pending.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F075 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for backupSite, restoreSite, cloneSite; no other manifest changes |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Bind only current owned action or observation in existing Apps/Dashboard projection when available; no early Dashboard creation |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F075-JOIN** — `typescript/test/benchEffects.test.ts` / `RINT-F075-JOIN`. Fixture: Existing F010 dashboard + F075 recovery Expected: Exact recovery command reachable, no early acquisition or fallback; verified disposable target required. Command: `node --test --test-name-pattern="^RINT-F075-JOIN$" typescript/test/benchEffects.test.ts`.

Bind all 19 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

**Feature F075 — Site backup, restore and clone**

Existing status: NOT PRESENT AS DISTINCT APPROVED FEATURE. Existing source evidence: Frappe site.py:137–449,827–935; W01/W03

Gap to close (verify actual checkout): Backup/restore/clone is an independently verifiable recovery workflow with artifact identity, post-restore verification and privileged overwrite boundaries, beyond ordinary site CRUD.

Approved scope: No prior separate feature identity; candidate only.

Required result: Create a DB-only and full backup for disposable site A; verify files and restore into disposable B; confirm B schema/data marker and A unchanged. Additive r0.1.1 requirements: RF-P02-C019: List scoped verified backup artifacts; DB/config and optional files subject to capability; restore/clone to explicitly chosen disposable target with artifact validation; typed target and verified backup proof for any separately qualified overwrite; no force/no-backup default.

Negative/edge cases: Incomplete/foreign archives, target collision, insufficient disk, cancellation, restore failure/partial site, secret-bearing config; refuse unconfirmed overwrite. Additional explicit edge/negative acceptance: RF-P02-C019: Foreign/incomplete artifact, wrong target, low disk, cancellation or secrets → Reject unsafe restore/overwrite; partial result and redaction explicit

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C18 projection and C16 effect gateway; B01 site identity/trust and B02 F006/F009 maintenance/health. F075 owns scoped artifact lifecycle (metadata, not a new persistent index); artifact identity binds canonical host/Bench/source site, backend/version and qualified native format, requested type, member paths and observed size/digest/completeness with observation time. DB-only includes qualified DB/config artifacts, full additionally requested public/private files; absence of files in DB-only is not failure and never implies full backup. List only authorized artifact roots, validate containment, no symlink/traversal, stream digest checks, protect secret-bearing configuration and artifact access; only redacted metadata in panel/history. Exact native capabilities, compatible source/target backend/version, path and free space must be independently qualified; no guessed flags, remote fallback or default force/no-backup. Backup preview is effect-free; fresh captured source and destination authorization at dispatch; native success alone not verified artifact, independently verify all requested members and record receipt. Restore/clone require explicitly selected distinct disposable target, current artifact proof, exact target/path/capability and independent capacity check; F001 handles any separately authorized site creation, F075 restores only after verified prerequisite. Existing target overwrite only separately qualified disposable operation with exact typed target, current independently verified target backup proof and fresh explicit authorization; otherwise deny. No source overwrite, automatic production mutation, archive extraction outside authorized scope or implicit data transfer. Recheck identities/receipts at dispatch; B14 one mutation/Bench, B16/B19 bounded redacted output, B30 actual exit; cancellation after possible effect indeterminate until independent reconciliation, incomplete artifacts/partial targets visible, no automatic rollback, cleanup or retry. Success requires independent target schema/data marker and requested file witnesses with source A unchanged; DB-only no full-files claim. Keep native Desk download backup UI excluded. B06 paged artifact list, B21 static projection, B13 if live verification reads applicable; archive I/O separately measured, no new resource limits. Installed command grammar, safe archive handling and target verification remain qualification gates.

Owner C18; collaborators C01 C02 C05 C16; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 13 parents; 19 scenario families. Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Site backup, restore and clone. No new effect authority.

### UI layout and interaction implementation — Backup, restore and clone

```text
Recovery — captured source host / Bench / site
Artifact   Observed time   DB-only / full   Verified / incomplete
Kdb        ...             DB-only          Verified (redacted metadata)
[Review backup…]   [Review restore / clone…]
Restore: artifact + exact distinct disposable target + compatibility/capacity
  Overwrite only separately qualified with verified target backup and typed target
  [Cancel] [Confirm exact effect]
```
No raw backup/config content in ordinary views. Disable incomplete, stale or incompatible artifacts and unsafe target. DB-only does not imply full files. Preview effect-free; show indeterminate/partial on post-dispatch cancellation until independent verification; source unchanged. No automatic cleanup/retry/rollback.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/commands/bench_ui.ts`, `typescript/test/benchEffects.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB03-F075-05` | Restore verified Kdb to explicitly selected disposable beta.test, target prepared and eligible, separately authorized | Independent B schema/data marker A-copy; DB-only files not asserted; A marker A unchanged |
| `RB03-F075-10` | Target equals A, wrong host, production, existing target without explicit qualified overwrite | Reject; zero dispatch; source/target unchanged; no force/no-backup defaults |
| `RB03-F075-13` | Insufficient/unknown free space before backup or restore | Reject when insufficient or required capacity cannot be established; no assumption of success; no unqualified size threshold |
| `RB03-F075-14` | Cancel before dispatch, during backup write, during restore after possible DB write, independently | Before dispatch no effects; incomplete artifacts or indeterminate/partial target afterward; no automatic rollback/retry; actual exit lease |
| `RB03-F075-15` | Restore exits nonzero after B schema changed or exits zero but B marker wrong | Partial/failed or unverified as observed, not success; do not delete B or retry automatically; A untouched |
| `RB03-F075-17` | Show list of verified and incomplete artifacts with host/source/time/type, exact target preview, cancel, stale and error states | Only verified eligible artifacts selectable for restore; typed overwrite confirmation separate; no generic Desk backup screen |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F075 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F075 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F075 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/apps_webview.ts | scoped MODIFY / retain if already sufficient | C18 | F075 only: C18 view projection and typed messages for exact feature; no direct shell/credential handling. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/status.ts | scoped MODIFY / retain if already sufficient | C18 | F075 only: read-only selected-context/lifecycle status projection. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F075 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F075 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F075` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->

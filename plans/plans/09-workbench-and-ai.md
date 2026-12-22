# Plan 09 — Explorer, tests, debugging, workbench, AI/MCP and CI

**Storage invariant:** Use the SQLite-backed capture/query design in Plan 03 after WP-04-A; no resident workspace mirror or legacy fallback.


<!-- task I-F015 -->

## 69 — I-F015: Frappe App Tree View

Prerequisite: I-F073. Components: C18 C07 C02 C20.  Resource budgets: B03 B05 B06 B07 B08 B09 B10 B14 B15 B20 B21 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/doctypeInspector.test.ts` | 27 |
| `typescript/test/sqliteIndexProjection.test.ts` | 1 |


### RINT-01 — native App Explorer registration and lazy source routing

Baseline `frappe_apps` is a webview, and TreeViewHelper is a client/status helper, not registered native TreeDataProvider. At this checkpoint extend that existing owner with native TreeDataProvider in the same `frappe` container using the new selected view ID `frappe_explorer`; register once via `window.registerTreeDataProvider` or `createTreeView` (choose one; retain disposable), contribute exact native view in `package.json`, no separate filesystem crawl. Keep `frappe_apps` as Bench control summary and any still necessary qualified detail; retire duplicate full source tree browsing there when the native Explorer owns it, preserve source navigation, app/module/hook/report/DocType discovery and search via the new view and existing `findDocType`. No second inventory. Tree item keys include host/root/app/module/kind/qualified source key, not label. `getChildren` calls existing SIDX `frappe/get_data` children page, paging node explicit, `getTreeItem` creates only bounded presentation. `findDocType` uses existing SIDX search/selection, not all names. Refresh coalesces generation; site/epoch change resets page tokens; never open arbitrary raw path. Native tree item context action for Inspector becomes available only at F063; source/report/Desk/Graph actions follow their already-qualified owner, no later graph implementation now. Source-only roots work. Register command/menu only where owner exists, distinct typed node contextValue; no new app index or old DTO. F063 exact scope later admits connecting existing tree context menu. Actual host test expands native tree and checks bounded query receipts, not just provider function return.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Register native Explorer and bind existing findDocType current query |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Retire duplicate source tree projection after native cutover; preserve Dashboard |
| `package.json` | PACKAGE | Contribute native frappe_explorer view and exact menus; no future feature contributions |
| `typescript/test/doctypeInspector.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F015-01** — `typescript/test/doctypeInspector.test.ts` / `RINT-F015-01`. Fixture: Activate actual contributed native frappe_explorer and expand app/module/doctype on 201-item fixture; invoke findDocType Expected: One native provider; bounded SIDX app-summary/children/search, continuation only explicit; same qualified identity across paths, no full DTO or duplicate browsing owner; correct empty/partial and stale rejection. Command: `node --test --test-name-pattern="^RINT-F015-01$" typescript/test/doctypeInspector.test.ts`.

Bind all 13 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Native tree expansion and global server-side search on completed app-summary/children/search port; preserve UI design and all original open/copy/nav. B06/B09; release hidden pages; no full nested DTO, no reintroducing cache. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T43 — `typescript/test/sqliteIndexProjection.test.ts::explorer_lazy_scope`**

Fixture: 200+ children and server-side search, expanded and collapsed groups, disconnected site

Assert: Qualified exact page and global search, count/provenance, no hidden full inventory; B06/B09/B21 and approved native UI preserved.

Preserves: F015,UI acceptance. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `typescript/test/sqliteIndexProjection.test.ts` | VERIFY | SCOPED MODIFY exact SIDX test cases SIDX-T43 only; all NOT_RUN until execution. |

**Feature F015 — Frappe App Tree View**

Existing status: PARTIAL. Existing source evidence: typescript/src/views/apps_webview.ts: FrappeAppsWebviewProvider and renderDocTypeNode; typescript/src/extension.ts: registers frappe_apps, openDocTypeController/openDocTypeSchema.

Gap to close (verify actual checkout): App/module/DocType tree, controller/schema links and hook navigation exist; complete JS/test-file quick-open set, per-app metadata files and per-site config quick links not established. Do not expose secrets through diagnostics.

Approved scope: Preserve explorer; no UI changes.

Required result: Show app/module/DocType and related file nodes; distinguish source apps from site-installed apps. Additive r0.1.1 requirements: RF-P02-C034: Index source list settings, indicators, dashboard transaction groups, internal/nonstandard links, exported Workspace/Page/Number Card/dashboard/report sources and related DocTypes; distinguish relation kinds and navigate source or qualified native Desk separately, no effective visibility claim.

Negative/edge cases: No bench; missing files; duplicate display names; dynamic/custom DocType; stale refresh; pagination and keyboard. Additional explicit edge/negative acceptance: RF-P02-C034: Dynamic related link, inaccessible asset, unknown live permissions → No inferred visibility or schema foreign key; no native designer

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C18 app explorer projection, C07 canonical source index and C02 captured context. Native tree/navigation first; retain existing app/module/DocType and related file inventory without independent filesystem scan or parallel index. Identity uses qualified root/app/module/DocType/source path, not display text; source availability and installed app observations independent. Source-only workspace usable; absent Bench, no metadata, inaccessible paths, dynamic-only and custom definitions distinct. Show actual controller/schema/form/list/dashboard/test files and authorized app metadata/site config links; sensitive config contents never enter projections. Related source kinds: list settings, indicators, dashboard transaction groups/internal/nonstandard links, exported Workspace/Page/Number Card/dashboard/report; distinguish declared relation kinds from schema links, unknown callable target or unsupported JSON unknown; no inferred visibility or ACL. Separate native Desk and source actions (F016), inspector entry F063, graph F070 and report F077. Preserve exact revision/range and authorized path at open, never guess missing files. Search and paging use existing bounds B06; typed messages B10, CSP/escape, B08/B09 if rich detail, B21 responsiveness, teardown B30; hidden/disposed release read projections only. Keyboard navigation, focus, breadcrumbs, theme/high contrast, loading/empty/error/partial; no native Desk builder.

Owner C18; collaborators C07 C02 C20; Technical verification requirements G01 G02 G03 G07 G08 G11 G12 G13 G14 G16 G17. 13 parents; 13 scenario families. Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Frappe App Tree View. No new effect authority.

### UI layout and interaction implementation — App Explorer tree

```text
FRAPPE APPS                             [Search] [Collapse all]
Context: alpha / selected site A (or source-only)
All | DocTypes | Reports | Hooks     (existing Apps filter surface)
▾ frappe          repository / installation (separate)
▾ erpnext
  ▾ Accounts
    ▾ Sales Invoice           [Inspect] [Open verified source]
      schema.json / controller.py / form.js / tests (only if found)
  ▸ Reports / Hooks (qualified source)
```
Reuse `TreeViewHelper` and `FrappeApp` inventory; existing Apps webview already has search/filter tabs and per-row rendering. Native app→module→DocType navigation first, bounded lazy expansion, same canonical identities as Inspector. Existing capabilities may be reused but later Inspector/report/graph features are not implemented in this slice. Distinguish source artifact presence from actual site installation/visibility. Do not synthesize filenames or infer live permission. Verify exact current path and range for open; label partial and unavailable, use accessible tree/filter navigation.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/tree_view_helper.ts`, `typescript/src/models/FrappeApp.ts`, `typescript/test/doctypeInspector.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB04-F015-06` | Role-hidden custom workspace, unknown widget, malformed nested JSON, missing site, unsafe URL (separate) | No effective visibility claim; malformed partial, source only if authorized, no external unsafe link |
| `RB04-F015-08` | Same basename in another app, symlink outside root, forged stale webview open request | Exact scoped file only; deny outside/stale, no file write |
| `RB04-F015-10` | Keyboard site→app→module→DocType, filter, high contrast, empty/error/partial states | Focus clear, native-first tree, no duplicated Desk UI |
| `RB04-F015-11` | 401 nodes + oversized record; 33 cursors; close/reopen 10 times | B06 bounds/typed oversize and stale cursor, B08/B09/B10 as applicable, B21 measured, no leaked leases/listeners |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/tree_view_helper.ts | scoped MODIFY / retain if already sufficient | C18 | F015 only: native explorer projection and authorized navigation only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/models/FrappeApp.ts | scoped MODIFY / retain if already sufficient | C18 | F015 only: existing app identity/provenance projection; no independent store. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/doctypeInspector.test.ts | conditional CREATE or reuse existing owner | VERIFY | F015 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/explorer-and-doctype-inspector.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F015 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F015 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F015` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F016 -->

## 70 — I-F016: Desk Quick-Open

Prerequisite: I-F015. Components: C18 C07 C02 C20.  Resource budgets: B03 B05 B06 B07 B08 B09 B10 B14 B15 B20 B21 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/benchEffects.test.ts` | 19 |


### RINT-01 — native Desk navigation wiring

Register `frappe-vscode.openDesk` command/contribution at F016, native tree item or explicit Dashboard action delegates same C18/C16 qualified route owner. Use approved captured origin and route grammar, no arbitrary renderer URL, no credential-bearing URL, no live acquisition from source. Bind current action token and exact site context before native `openExternal`; wrong/unqualified origin or remote port mapping disabled. Rejoin Dashboard and Explorer integration, not duplicate browser owner; no F063 Inspector activation yet.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only I-F016 existing handler binding / owned registration and disposal; no unrelated activation change |
| `package.json` | PACKAGE | Only exact owned command contributions/menu/enablement for openDesk; no other manifest changes |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Bind only current owned action or observation in existing Apps/Dashboard projection when available; no early Dashboard creation |
| `typescript/test/benchEffects.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F016-JOIN** — `typescript/test/benchEffects.test.ts` / `RINT-F016-JOIN`. Fixture: Existing dashboard and native Explorer Desk links Expected: Same qualified route owner, no arbitrary URL or automatic browser open. Command: `node --test --test-name-pattern="^RINT-F016-JOIN$" typescript/test/benchEffects.test.ts`.

Bind all 9 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

**Feature F016 — Desk Quick-Open**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_code_lens; typescript/src/extension.ts: command inventory.

Gap to close (verify actual checkout): No Desk List/Form/Customize/Role Permissions browser navigation action.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Open correct site Desk list/form/customize/permissions route with encoded name and qualified context.

Negative/edge cases: No site URL; Single DocType; child table; untrusted URI; remote port unavailable.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C18 native navigation and C02/C16 captured context with F011/B01. Project only explicitly qualified native Desk routes for list, form, Customize Form and Role Permissions, plus delegated native destinations from other owners. Route adapter uses observed version-qualified route patterns, canonical approved HTTP(S) origin and correct path/query component encoding exactly once; never construct from raw untrusted URL or credential-bearing data. Single DocType uses qualified singleton route, child table has no standalone record route unless actual qualified native destination exists; form requires known record identity or qualified native navigation route, not fabricated record. No site URL, denied workspace, stale target, remote port not forwarded or unsupported route: disabled with reason, no localhost/other-site fallback. Preview or source navigation does not open browser; explicit user action revalidates origin, scope and remote mapping, then native open external only. Do not assert permissions, login or record existence from link; browser/host result distinct from page success. No login automation, live query or schema mutation; no new Desk UI. B21 only local projection, network/browser outside service target, existing cancellation and lifecycle contracts.

Owner C18; collaborators C07 C02 C20; Technical verification requirements G01 G02 G03 G07 G08 G11 G12 G13 G14 G16 G17. 9 parents; 9 scenario families. Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Desk Quick-Open. No new effect authority.

### UI layout and interaction implementation — Qualified native Desk routes

Native QuickPick or explicit link for supported verified List/Form/Customize Form/Role Permissions destinations only when exact site/origin/identity/route qualification permits. Do not guess route grammar or embed a second Desk builder. Preview or display target site separately from editor file navigation; refuse unknown/unsafe route, wrong site or revoked capability. Browser navigation is not proof of action completion.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/tree_view_helper.ts | scoped MODIFY / retain if already sufficient | C18 | F016 only: native explorer projection and authorized navigation only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_ui.ts | conditional CREATE or reuse existing owner | C18 | F016 only: C18 exact native UI/intent projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/benchEffects.test.ts | conditional CREATE or reuse existing owner | VERIFY | F016 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/explorer-and-doctype-inspector.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F016 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F016 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F016` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F008 -->

## 71 — I-F008: CodeLens `bench execute`

Prerequisite: I-F016. Components: C12 C18 C25 C16 C07.  Resource budgets: B03 B04 B05 B06 B07 B08 B14 B15 B16 B19 B21 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 11 |
| `typescript/test/editorNavigation.test.ts` | 20 |


### RINT-01 — CodeLens activation and guarded dispatch

Bind new explicit `frappe-vscode.benchExecute` registered host command to actual C12 lens produced by LSP, with exact typed source/target/revision and qualified literal args, C16 preview/confirmation and actual captured site. `package.json` contribution and `extension.ts` activation only at F008; no dynamic code evaluation, inferred patch history or effect on lens discovery; C03/lsp_server existing admitted path for lens output only. Run/debug/navigation remain separate; direct forged command invocation must pass same admission. Actual test checks real registered handler and lens command matches, not just lens string. Reuse C16 and existing native terminal only where qualified.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Register exact benchExecute lens action and C16 delegation |
| `typescript/test/editorNavigation.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 15 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Selected source callable and exact current scope query; lens display no effect. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F008 — CodeLens `bench execute`**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_code_lens creates Frappe Hooks lenses on bound controller classes.

Gap to close (verify actual checkout): No bench execute CodeLens for top-level functions/patches.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Show run lens for supported indexed function or patch, preview qualified callable and literal args, execute only after approval. Additive r0.1.1 requirements: RF-P02-C022: Offer applicable lenses: DocType controller/schema → source, inheritance/hooks, Desk, tests; controller events → handlers, overrides, references; whitelisted endpoint → JS callers, contract, execute/debug only if qualified; patch → registration/history; test → run/debug/rerun; report → filter/backend/Desk; scheduler → registration/schedule; JSON and Jinja → verified schema/related source. Navigation lenses do not execute; effects delegated to existing owners. RF-P02-C023: Compute context-specific lens eligibility and lazily resolve action details with user-configurable density/visibility; currentness, cancellation and overlays respected. Reuse reference and test facts; no eager live acquisition. RF-P02-C024: Preview proven callable and literal-only args, captured site/host, possible effects and separately authorized operation; source navigation/contract preview is read-only; empty result not success, no automatic retry.

Negative/edge cases: Nested or ambiguous method; unsaved source; unsafe argument; side-effecting call; switch during confirmation; no arbitrary expression execution. Additional explicit edge/negative acceptance: RF-P02-C022: Ordinary unrelated function/string, unknown dynamic target, unsupported version, missing test discovery → No incorrect lens, execution or inferred relation; explain unsupported where applicable RF-P02-C023: Rapid scroll/edit, disabled lenses, canceled or late response → No stale/hidden lens action or unbounded analysis; measure applicable budget RF-P02-C024: Dynamic expression, untrusted workspace, stale unsaved source or target switch → Reject or requalify; no arbitrary eval, misdirected action or duplicate effect

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C12 semantic lens provider, C07 shared facts, C18 host projection and C16/C25 guarded action route. A01–A02 own semantic identities, exact ranges and proven reference classifications. Derive only applicable lenses from known syntax/role and qualified capabilities: controller/schema source, hooks, tests, Desk; controller event handlers/references; whitelisted endpoint contract/JS callers and qualified run/debug; registered patch source/registration/history; test run/debug/rerun via F047/F048/F064; report source/filter/backend via F077 and native link via F016; scheduler registration/schedule via F072/F062; JSON/Jinja schema/related source. No independent scanner, runner or live fetch on lens discovery. Capture source revision, app/root, range, semantic target and generation; lazy resolve against same identity/currentness, disable/hide stale, ambiguous or unsupported actions. Configurable visibility/density within existing settings ownership; no duplicate lenses for same intent and target. Navigation is distinct from execution. Run lens only for proven supported indexed callable or registered patch with qualified command semantics and saved matching revision; do not treat patch execution as migration or mark history. Parse only typed literal arguments accepted by the qualified adapter; never evaluate expressions, interpolate shell or auto-dispatch. Preview exact callable, target, argument values with secret-safe handling, and possible effects; fresh confirmation and revalidation via B01/B02 and C16. Side-effecting target without qualified operation denied; cancellation after possible effect indeterminate until observation; no automatic retries. Result status is observed, not inferred from empty output. Test/debug/Desk/patch history delegate actual owners; unsupported capability distinct from empty. B21/P22 interactive budgets and B16/B19/B30 effect lifecycle unchanged.

Owner C12; collaborators C18 C25 C16 C07; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 16 parents; 15 scenario families. Documentation: docs/bench-and-sites.md; docs/editor-intelligence.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/bench-and-sites.md; docs/editor-intelligence.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. CodeLens `bench execute`. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F008 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F008 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F008 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F008 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/vscodeapi.ts | scoped MODIFY / retain if already sufficient | C25 | F008 only: exact host editor mapping/navigation; no new source authority. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/editorNavigation.test.ts | conditional CREATE or reuse existing owner | VERIFY | F008 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F008 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F008 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F008 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F008` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F062 -->

## 72 — I-F062: Effective Execution Chain (CodeLens & Side Panel)

Prerequisite: I-F008. Components: C07 C12 C18 C21.  Resource budgets: B03 B04 B05 B06 B07 B08 B09 B14 B15 B18 B21 B24 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 11 |
| `typescript/test/doctypeInspector.test.ts` | 17 |


### RINT-01 — shared execution chain before Inspector

Existing CodeLens `peekHookLocations` is internal `extension.ts` registration; reuse guarded exact URI/range navigation from S03 and C07 chain query. Establish one typed current source-chain projection for Hooks, not a duplicate panel scanner. Existing source-only CodeLens and qualified native side detail work without Inspector. At F063 delegate Hooks tab to this same owner; do not activate Inspector now. No live query or inferred runtime ACL/order. Preserve A03/VCP hook ordering proof.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Only existing peekHookLocations typed guard delegation if needed |
| `typescript/src/tree_view_helper.ts` | C02/C18 | Shared current chain projection binding |
| `typescript/test/doctypeInspector.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.


Bind all 13 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Selected effective execution chain via ordered hook and symbol queries, verified order/opaque status; no merged whole-workspace graph. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F062 — Effective Execution Chain (CodeLens & Side Panel)**

Existing status: PARTIAL. Existing source evidence: python/lsp_server.py: _compute_code_lens builds controller hook summary and peek locations; typescript/src/extension.ts: peekHookLocations; python/frappe_engine/hooks_evaluator.py: get_doctype_hooks; python/mcp_protocol.py: _tool_trace_doctype_hooks.

Gap to close (verify actual checkout): Existing lens and cross-app lists do not provide complete ordered execution chain and dedicated side panel; extend_doctype_class mixin chain absent from returned hook buckets; wildcard and named event grouping is not a proof of global execution order.

Approved scope: Split — hook provenance dependency; X-Ray UI deferred.

Required result: Display controller/inheritance/hooks/form handlers with source provenance and active app order where known. Additive r0.1.1 requirements: RF-P02-C038: Navigate exported workflow states/transitions/roles/conditions and permission hooks with source provenance, no evaluation or effective ACL inference without qualified context; native Desk owns administration and transition UI.

Negative/edge cases: Wildcard/tuple hooks; override conflicts; unknown runtime order; stale site; dynamic contributor. Additional explicit edge/negative acceptance: RF-P02-C038: Dynamic condition, unknown effective user, unauthorized live data → No execution, computed ACL claim or designer

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C07 existing hook evaluator/semantic facts and A02 exact definitions, C12 CodeLens, C18 projection, C21 Inspector Hooks tab. One source-backed chain projection for controller inheritance, override and qualified extend mixins, doc_events (named, wildcard, tuple, ordered handler list), parent/child form handlers and permission hooks. Show exact registrations and definitions separately, source/app identity, applicability, event and observation provenance. Do not flatten Python method dispatch, server event hooks and client events into a single invented total order; separate known local ordering from site-qualified active app order and actual runtime observation. Unknown installed order, conflicting overrides, dynamic registration, missing import, inheritance cycle or version-ineligible extension mark partial/ambiguous; never evaluate/import application code to discover order. Reuse VCP hook rules and A05 grammar unchanged. Workflow states/transitions/roles/conditions and role declarations, permission_query_conditions and has_permission are source navigation only; distinguish source conditions from evaluated permissions, no transition or ACL computation, no native designer. Native Desk link delegates F016. Static projection offline; no implicit live read, authorized acquisition only through owning service. Exact currentness and scope on links, bounded B06/B21; graph-like view only existing F070 where applicable; B08–B10 and B30 on rich projection. No additional diagnostics or inferred runtime certainty.

Owner C07; collaborators C12 C18 C21; Technical verification requirements G01 G02 G03 G07 G08 G11 G12 G13 G14 G16 G17. 15 parents; 13 scenario families. Documentation: docs/explorer-and-doctype-inspector.md; docs/editor-intelligence.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/explorer-and-doctype-inspector.md; docs/editor-intelligence.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Effective Execution Chain (CodeLens & Side Panel). No new effect authority. Shared chain projection precedes Inspector; do not create independent panel or duplicate semantics.

### UI layout and interaction implementation — Effective execution chain / Hooks projection

```text
Sales Invoice — captured source context
Controller / inheritance     [source definition]
Override contributors        observed order / ambiguous / unknown
Document events              event, target, wildcard/tuple, registration source
Form handlers                parent or child role, exact handler source
Workflow / permissions       source declarations only (no effective ACL claim)
```
Reuse existing CodeLens and shared hook facts. The focused Hooks view and CodeLens use the same chain; select exact registration or definition deliberately. No code execution, permission evaluation or false effective-order display. When the unified Inspector is available, it delegates this projection; do not create a duplicate final Hooks provider in the meantime.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/doctype_inspector.ts`, `typescript/test/doctypeInspector.test.ts`. No new source path is authorized.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F062 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F062 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F062 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F062 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F062 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/doctype_inspector.ts | conditional CREATE or reuse existing owner | C21 | F062 only: read-only inspector projection and existing delegated routes, no engine/SQL/test execution. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/doctypeInspector.test.ts | conditional CREATE or reuse existing owner | VERIFY | F062 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/explorer-and-doctype-inspector.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F062 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F062 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F062 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F062` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F045 -->

## 73 — I-F045: Separate Test Panel

Prerequisite: I-F062. Components: C22 C02 C16 C18.  Resource budgets: B06 B08 B10 B14 B15 B16 B17 B19 B20 B21 B24 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/testDebugLogLifecycle.test.ts` | 26 |


### SIDX-01 — index consumer constraint

Authorized test inventory via bounded app/source queries, native TestItems only real presentation; no duplicate file list. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F045 — Separate Test Panel**

Existing status: COMPLETED. Existing source evidence: typescript/src/extension.ts: instantiates FrappeTestController; typescript/src/testing/frappeTestController.ts: constructor creates VS Code TestController, discoverAllTests and refreshFile create file/class/method items.

Gap to close (verify actual checkout): Uses Testing API; discovery cap 250 files per app and prefers custom apps. No runtime discovery assertion.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Discover test hierarchy and expose supported profiles in native Testing view.

Negative/edge cases: Duplicate names; inherited test; discovery cancel; stale site; no executable test inferred from file alone.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C22 native VS Code Testing controller and existing FrappeTestController/Core paths, C02 generation-bound protocol and C16 effects. No second panel, index, independent Inspector runner or dynamic module import for discovery. Candidate discovery identity is canonical host/Bench/root/app/module/file/class/method and declaration provenance; parameter instance ID belongs to qualified runner enumeration, not fabricated from a display label. Static declarations, inherited tests with proven concrete test class and qualified inheritance, known non-tests/helpers and dynamic/unknown cases are distinct. Keep source revision/overlay, site context and qualified runner capability separate; a test file alone proves no runnable leaf. App/module/DocType hierarchy uses actual source association; missing or ambiguous DocType association remains unbound. Incremental discovery must reconcile deletion, renaming, parse errors, duplicate names and out-of-order generations; never retain stale runnable selections. Existing observed 250-file per-app discovery cap is not a completeness guarantee; no silent truncation, expose coverage/continuation and qualify native Testing representation; prioritize custom apps without excluding eligible core tests. Native profiles reflect exact qualified capability (Run, Debug via F064, rerun via F047), not mere presence of a file. Discovery never runs tests or imports application code; any actual runtime enumeration requires separate explicit authorized runner action, disposable target and C16 admission, not auto discovery. B04 Tests reveals the same identities and status; no live acquisition or effect when opened. Respect workspace trust and path checks, release observers on disposal, use B06 only for new paged projections where supported; native Testing must not silently truncate. B16/B24/B30 and existing C22 lifecycle remain controlling.

Owner C22; collaborators C02 C16 C18; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 9 parents; 17 scenario families. Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Separate Test Panel. No new effect authority.

### UI layout and interaction implementation — Native Testing view

```text
FRAPPE TESTS (VS Code Testing)
▾ App / module / file
  ▾ Class A
    test_ok
    test_fail
  ▾ Class B
    test_ok
```
Use existing `FrappeTestController` (native controller ID `frappe-vscode.tests` in frozen source). Keep class/method identity and qualified parameter leaves, actual discovery status, stale/unknown distinct. Native reveal and selection never run a test. Inspector Tests is a projection of these same IDs, not another tree/runner. F046–F048 and F064 retain their own implementation order.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/testing/frappeTestController.ts | scoped MODIFY / retain if already sufficient | C22 | F045 only: C22 native Testing controller or qualified app-debug route; no extension server debugger reuse. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/testing/frappeTestCore.ts | scoped MODIFY / retain if already sufficient | C22 | F045 only: exact discovery, test identity and result projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/testDebugLogLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | F045 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F045 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F045 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F045` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F046 -->

## 74 — I-F046: Auto-Expand Context

Prerequisite: I-F045. Components: C22 C02 C16 C18.  Resource budgets: B06 B08 B10 B14 B15 B16 B17 B19 B20 B21 B24 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/testDebugLogLifecycle.test.ts` | 23 |


### SIDX-01 — index consumer constraint

Reveal selected test association by exact source/owner query; do not construct all-app tree. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F046 — Auto-Expand Context**

Existing status: PENDING. Existing source evidence: typescript/src/testing/frappeTestController.ts: constructor watches saves, file changes and app state; no active-editor reveal/expand handler.

Gap to close (verify actual checkout): No context-based test tree auto-expand; file labels include app but no app-level tree.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Reveal contextually relevant test item without stealing focus or expanding all nodes.

Negative/edge cases: Multiple candidates; no test; user collapse; rapid editor changes.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse F045 current native tree and A02 proven source-role navigation. Active editor source identity and cursor range resolve to nearest proven test declaration or uniquely correlated DocType/test file; prefer exact method then class/file; multiple eligible candidates remain ambiguous and offer explicit user selection, not automatic guesses. Reveal only relevant ancestors without stealing editor focus, selecting a different site, triggering runs or expanding unrelated nodes. Preserve explicit user collapse; automatic reveal does not fight it until explicit reveal or a genuinely new context. No match, untitled, excluded/unsafe paths, parse uncertainty and stale generation cause no reveal; user command can use current authorized result only. Coalesce replaceable editor events; discard late results by context/revision/sequence, detach on close/dispose, no new watcher or polling owner. Native API reveal/expand feasibility and accessibility require qualification; if host cannot support precise no-focus semantics, explicitly unavailable rather than simulated unsafe UI. B04 Tests uses same reveal mechanism. Existing B20/B24/B29/B30 applicable ownership/cleanup; no new numerical cap or native result truncation.

Owner C22; collaborators C02 C16 C18; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 9 parents; 14 scenario families. Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Auto-Expand Context. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/testing/frappeTestController.ts | scoped MODIFY / retain if already sufficient | C22 | F046 only: C22 native Testing controller or qualified app-debug route; no extension server debugger reuse. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/testing/frappeTestCore.ts | scoped MODIFY / retain if already sufficient | C22 | F046 only: exact discovery, test identity and result projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/testDebugLogLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | F046 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F046 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F046 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F046` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F047 -->

## 75 — I-F047: Granular Execution

Prerequisite: I-F046. Components: C22 C02 C16 C18.  Resource budgets: B06 B08 B10 B14 B15 B16 B17 B19 B20 B21 B24 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/testDebugLogLifecycle.test.ts` | 35 |


### SIDX-01 — index consumer constraint

Exact selected test set from native owner; bounded queries for needed source; preserve actual execution selection/authorization. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F047 — Granular Execution**

Existing status: PARTIAL. Existing source evidence: typescript/src/testing/frappeTestController.ts: runTests groups leaf methods by app/module, invokes bench --site ... run-tests --app ... --module ...; one method adds --test; only Run profile.

Gap to close (verify actual checkout): Single method/file execution present. No dedicated DocType/app selection or Debug profile. Multiple selected methods in same module can run entire module; selected subsets are not faithfully isolated.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Run chosen app/module/DocType/test granularity with supported args and publish results. Additive r0.1.1 requirements: RF-P02-C035: Granular discovery/run/debug/rerun failed, skip reason and bounded result/log links; coverage only if actual runner provides it; no duplicate panel or static inference.

Negative/edge cases: Unsupported flag; canceled run; failure/skip; mixed selected sites; output truncation. Additional explicit edge/negative acceptance: RF-P02-C035: Runner lacks coverage, cancellation, delayed previous run or duplicate name → No fabricated coverage or wrong test selection

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C22 controller/run handles and C16 authorization/process gateway, B01 site capture and B02 process ownership; F064 owns debug transport/configuration. An explicit run request captures canonical Bench/root/app/site, runner version and capability, source revision, profile, selection and exclusions, run identity. Normalize app/module/DocType/class/method/parameter selection to exact qualified selectors and independently enumerated leaf set where known; deduplicate overlapping selection, preserve exclusions; never broaden a subset to whole module or app because runner lacks an exact selector. If exact selection cannot be expressed using one invocation or a qualified series of disjoint invocations, reject with reason; no generic shell fallback or silent all-tests run. Parameterized or inherited leaves require runner-proven concrete IDs/selectors; unsupported granular level unavailable rather than guessed. App-level selection may legitimately cover actual app tests, but no cross-site mixed request or implicit site switch. Require disposable test site or independently verified isolation and explicit authorization; production/unknown isolation denied, no automatic enable-test flag, migration or cleanup of user data. Capture qualified command arguments as argv and target; recheck before dispatch. Do not invent CLI flags, debug/coverage capability or test database guarantees. Run, Debug and rerun failed are native Testing intents; Debug delegates F064, rerun selects only prior proven failed IDs re-resolved at current source/capability, stale/missing excluded with explicit reason. Skip reasons, failures and coverage come only from actual attributable runner output, no assertion-based coverage or exit-only per-test success. C22/F048 own correlation. B14 conflicting effects, B15 four owned groups/host and one test/debug group/site by default, B16 output caps and redaction, B19 no durable secrets, B30 actual child exit before release. Cancellation stops admission and requests qualified owned-tree termination; not-yet-started leaves not reported passed, ambiguous external effects remain indeterminate until reconciliation. Output loss, unsupported flags, spawn failure, remote loss and partial runs report observed status without retry or hidden execution. No new runner, duplicate test panel, automatic live profiling, production testing or source changes. RF-P02-C035 and PX-15 preserved.

Owner C22; collaborators C02 C16 C18; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 12 parents; 23 scenario families. Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Granular Execution. No new effect authority.

### UI layout and interaction implementation — Selected test run preview

Native Run/Debug action reviews exact selected leaves, exclusions, captured site, isolation and qualified runner profile. Never broaden two selected methods to the whole module. Show unsupported selector as unavailable; deduplicate overlapping selections. Running/Cancel/status stays with actual run owner; no implicit execution from the Inspector or auto-rerun. Debug delegates F064 after qualification.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/testing/frappeTestController.ts | scoped MODIFY / retain if already sufficient | C22 | F047 only: C22 native Testing controller or qualified app-debug route; no extension server debugger reuse. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/testing/frappeTestCore.ts | scoped MODIFY / retain if already sufficient | C22 | F047 only: exact discovery, test identity and result projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/testDebugLogLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | F047 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F047 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F047 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F047` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F048 -->

## 76 — I-F048: Inline Status

Prerequisite: I-F047. Components: C22 C02 C16 C18.  Resource budgets: B06 B08 B10 B14 B15 B16 B17 B19 B20 B21 B24 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/testDebugLogLifecycle.test.ts` | 26 |

**Feature F048 — Inline Status**

Existing status: COMPLETED. Existing source evidence: typescript/src/testing/frappeTestController.ts: runTests calls started/passed/failed/errored and appendOutput; spawnBench streams stdout/stderr.

Gap to close (verify actual checkout): Method-name-based parsing and group exit status can misattribute individual outcomes on mixed runs; does not establish full per-test accuracy.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Display passed/failed/skipped status linked to correct test and run revision.

Negative/edge cases: Out-of-order results; canceled run; rerun; stale source; parser unknown outcome.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse F047 native run handle and C22 exact event correlation. Project each item by captured run identity plus qualified leaf identity (including class and parameter instance), selected site/root, source revision and event ordering; no method-name-only matching. Separate queued/started, observed pass/fail/error/skip with reason, canceled/not-run, unknown/incomplete and stale history. Terminal outcome requires attributable evidence; exit code alone or a truncated prefix never marks every selected leaf passed/failed. Duplicate events idempotent; contradictory terminal observations explicit ambiguous/error, not silently overwritten; out-of-order events buffered only within existing bounded output ownership, unresolved outcome unknown. Rerun creates a new run identity; late previous events cannot replace newer current status, nor may old source spans be applied to changed source. Preserve proven historical results tied to original snapshot where host supports, do not label them current. No false skip reason or fabricated coverage; coverage only actual runner-supplied qualified data via F047, distinguish unavailable from zero. Use native Testing results/inline affordances and B04 Inspector same status projection; redacted bounded output and authorized exact source links, no diagnostic publication changes or duplicate decorators with own result authority. Cancellation, transport loss and session disposal preserve actual proven outcomes while preventing late publication; release process and listeners only on actual ownership reconciliation. B16/B19/B20/B24/B30 controlling; no new persistence or unbounded per-test history.

Owner C22; collaborators C02 C16 C18; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 9 parents; 17 scenario families. Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Inline Status. No new effect authority.

### UI layout and interaction implementation — Attributable test status

Use native Testing and inline projection: queued/started, passed, failed/error, skipped with observed reason, canceled/not run, unknown/incomplete and historical stale. Include run/site/source revision provenance. Never color an entire group passed from exit code. A late result for A cannot update current B; output/source links revalidate current range. Unknown coverage differs from zero.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/testing/frappeTestController.ts | scoped MODIFY / retain if already sufficient | C22 | F048 only: C22 native Testing controller or qualified app-debug route; no extension server debugger reuse. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/testing/frappeTestCore.ts | scoped MODIFY / retain if already sufficient | C22 | F048 only: exact discovery, test identity and result projection only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/testDebugLogLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | F048 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F048 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F048 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F048` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F064 -->

## 77 — I-F064: One-Click Debug Configurations (`debugpy`)

Prerequisite: I-F048. Components: C22 C02 C16 C18.  Resource budgets: B06 B08 B10 B14 B15 B16 B17 B19 B20 B21 B24 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/testDebugLogLifecycle.test.ts` | 34 |

**Feature F064 — One-Click Debug Configurations (`debugpy`)**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_code_lens provides hook peek only; typescript/src/testing/frappeTestController.ts: Run profile only; typescript/src/common/server.ts and common/python.ts support extension language-server debugging.

Gap to close (verify actual checkout): No site-bound debug configurations for active method/patch, background workers or tests; extension-server debugging is unrelated.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Generate qualified debug launch for supported web/worker/test scenario and attach explicitly.

Negative/edge cases: debugpy absent; wrong remote interpreter; port occupied; existing launch config; production restrictions.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C22 native Testing/debug ownership and C16 effect admission, with B01 captured remote host/Bench/site/root/epoch, B02 executable and process ownership and B06 exact leaf selection. Application debug configuration is separate from existing language-server debug bootstrap; never alter that bootstrap, discover debugpy by installing it, or use desktop interpreter/path fallback. Candidate launch intent identifies explicit mode (web, worker, test; active method/patch only where exact existing scope and qualified runner support), authorized interpreter and executable identity, argv/cwd, source revision, site, test leaf selection if relevant, transport and source mapping. Plan/preview is not dispatch; capture and revalidate intent immediately before any configuration write, spawn or attach. Capability discovery must establish debug adapter, debugpy in selected remote environment, supported target/selector, port/address ownership and mapping; unavailable/ambiguous capability is explicit unavailable. No generic arbitrary Python/Bench execution fallback. Test debug delegates the unchanged selection and exclusions to C22/F047; reveal/open Inspector or config preview does not run. Require qualified isolated development/test site; production or unknown isolation denied. No automatic migration, install, scheduler activation or worker restart. Existing launch config is preserved; prefer an ephemeral native debug configuration if supported; persistent config change requires separate preview and explicit guarded host write, current revision and authorized path; do not overwrite user entries, silently merge duplicate names or write on cancellation. Session transitions proposed: preview → admitted → launching/attaching → attached → stopping/detaching → terminal, or failed/indeterminate; attach success requires adapter handshake tied to actual process/target, not spawn/port-open. Use qualified local/private transport or authorized remote tunnel, no broad network listener or exposed credentials; occupied port is reject/reselect with explicit renewed intent, not kill or attach arbitrary listener. Source mapping uses exact remote/local prefix boundaries, canonical authorization and unique longest qualified mapping; reject traversal, mismatched host, symlink escape, ambiguous or stale mapping; path existence alone cannot authorize navigation. B15 managed groups and per-site conflict apply to owned launch; separately qualified attach to user-owned process does not transfer ownership or justify termination. Track actual child tree and tunnel/session handles until exits; detach from external process without killing; stop/cancel only owned verified group, recheck process identity; late handshake after cancel/epoch retirement discarded, never launch again automatically. Remote disconnect after possible effect is indeterminate until independent reconciliation, no PID reuse kill. B16 bounded redacted stream, B19 secret lifetime and B30 shutdown; do not infer test success from attachment or exit alone. Native Run/Debug/Stop and source links use real adapter capability, preserve existing config/Testing status; no duplicate UI/runner. All target recipes, debug transport/mapping and adapter lifecycles require pinned version/host qualification.

Owner C22; collaborators C02 C16 C18; Technical verification requirements G01 G02 G07 G08 G09 G11 G13 G14 G16 G17. 9 parents; 25 scenario families. Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. One-Click Debug Configurations (`debugpy`). No new effect authority.

### UI layout and interaction implementation — Application debugging

```text
Debug target: qualified web / worker / selected tests
Host + Bench + site  |  Interpreter / adapter  |  Source mapping
Port / private transport or qualified tunnel  |  Owned or external
[Review ephemeral config] [Cancel] [Start/Attach if qualified]
```
Use native debug surface; persistent launch configuration requires separate guarded preview/write. Never overwrite existing config or kill an unowned process. Actual handshake before attached; Stop owned process versus Detach external clearly distinct. Test selection unchanged. No automatic install, worker restart or environment fallback.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/testing/frappeTestController.ts | scoped MODIFY / retain if already sufficient | C22 | F064 only: C22 native Testing controller or qualified app-debug route; no extension server debugger reuse. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/bench_commands.ts | scoped MODIFY / retain if already sufficient | C16 | F064 only: existing C16 structured command dispatch/registration and guarded effect only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/testDebugLogLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | F064 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F064 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F064 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F064` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F065 -->

## 78 — I-F065: Structured Multi-Process Log Stream

Prerequisite: I-F064. Components: C22 C02 C16 C18.  Resource budgets: B06 B08 B10 B14 B15 B16 B17 B19 B20 B21 B24 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/testDebugLogLifecycle.test.ts` | 42 |


### RINT-01 — dashboard log delegation

At this owning checkpoint only, connect Dashboard persistent structured log action to the existing `FrappeLogStreamer` owner and existing `frappe-vscode.streamBenchLogs` registration. Earlier Dashboard finite terminal remains valid; no new stream owner or implicit subscription. Explicit selected authorized source/site or labelled Bench scope, bounded B17 streams/cursor, hide/dispose releases only view-owned resources, no termination of unrelated process. Rejoin F010 dashboard lifecycle/actual command reachability after qualifying F065.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Connect later-owned existing structured log action in Dashboard only |
| `typescript/test/testDebugLogLifecycle.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F065-JOIN** — `typescript/test/testDebugLogLifecycle.test.ts` / `RINT-F065-JOIN`. Fixture: Dashboard + actual structured log owner Expected: One explicit stream per selected authorized source; no second owner, dispose release; original RB03-F010-13 rejoin. Command: `node --test --test-name-pattern="^RINT-F065-JOIN$" typescript/test/testDebugLogLifecycle.test.ts`.

Bind all 29 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

**Feature F065 — Structured Multi-Process Log Stream**

Existing status: PARTIAL. Existing source evidence: typescript/src/views/log_streamer.ts: FrappeLogStreamer.streamLogCommand tails selected bench log in pseudoterminal, handles rotation; terminal link provider maps stack traces; typescript/src/extension.ts: streamBenchLogs.

Gap to close (verify actual checkout): No structured multi-process panel, worker filter or static asset noise toggle.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Stream bounded structured logs from selected process/site with filters and source link where valid. Additive r0.1.1 requirements: RF-P02-C036: Opt-in explicitly captured bounded timing/log/SQL metadata with correlation ID and source links, redacted; native Recorder link where qualified, no background recording or clone.

Negative/edge cases: Rotation/truncate; partial UTF-8; mixed streams; huge output; stale session; secret redaction. Additional explicit edge/negative acceptance: RF-P02-C036: Unrelated request, secret-bearing query, unavailable recorder → No fabricated correlation, leak or background capture

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C22 existing log_streamer and log_streamer_core plus C16 target/authorization, B01 session, B02 process ownership, B04 source navigation and B06 attributable test event status. Native output/detail projection with selected site/process/worker filter, severity if observed and static-asset noise toggle; preserve raw meaning via sanitized presentation, unknown severity/source remains unknown, filtering does not change cursor or collect other streams. A stream identity binds host, Bench, selected site or explicitly labelled Bench-wide process, authorized log source, file identity, generation, byte cursor and session epoch. Bench-wide log without proven site tag must not be represented as site-specific; site-filtered stream shows only proven attribution, unknown remains separate if user explicitly selects Bench-wide scope. Opening an allowed read-only log is explicit; no log modification/rotation, background recording, shell tail fallback, unqualified external source or duplicate log store. Recheck canonical authorization at open/reopen and before resolving links; realpath alone does not establish permission. B17: four active streams per host; initial tail/read <=64 KiB, ring <=1 MiB redacted bytes per stream, one watcher plus optional poll timer per stream. Async incremental read advances by actual bytesRead, coalesces watcher/poll events under one reader per stream, never allocates entire delta. Rotation detected by qualified file identity even when replacement is larger; truncation resets generation/cursor; partial reads, missing/replaced file, copy-truncate uncertainty or lost bytes produce explicit gap/currentness metadata, not fabricated complete history. Do not combine partial UTF-8 decoder or partial record across file generations; incremental decode valid split codepoints within same generation, invalid/partial at end explicitly incomplete. Initial mid-line tail and oversized/unparseable record handled as incomplete/omitted with byte range; do not treat truncated prefix as structured complete. Bound intermediate decode/redaction/framing and ring; drain in chunks, mark dropped/skipped byte ranges and lag, pause display without unbounded catch-up, explicit skip-to-tail only authorized captured stream, no silent gap. Redaction before retention/render/history/exception, including split secrets; use qualified structured allowlist, redact sensitive fields and SQL parameters, if safe framing/recognition unavailable omit unsafe record with count; no claim perfect arbitrary regex redaction. Escape hostile markup/control content, navigation only verified path/range and captured context; shared compact source lookup only subject to CRC equivalence. F065 PX-16/C036 retains explicit opt-in per captured request/worker timing/log/SQL metadata, bounded redacted metadata and source link only; recording off/denied/unavailable does not start recorder, no automatic profiling or raw SQL trace viewer, no AI export. Correlation requires trusted exact context and correlation identity from qualified source; timestamp proximity alone or reused ID across sites/epochs not proof; incomplete/truncated trace marked partial, no fabricated SQL/timing. Native Recorder link via F016 only where qualified, not automatic navigation or duplicate dashboard. B16 finite output distinct from B17 log ring; B19 no secret persistence, B20 local opt-in event limits, B24/B30 close observer/timer/fd/decoder/subscriber and revoke epoch; old callbacks cannot close replacement or update current view; closing view never stops Bench or user-owned process. Actual capabilities, log format, identity/rotation, safe framing/redaction, Recorder route, attribution, host mapping and resource measurement require qualification.

Owner C22; collaborators C02 C16 C18; Technical verification requirements G01 G02 G08 G09 G11 G13 G14 G16 G17. 12 parents; 29 scenario families. Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/testing-debugging-and-logs.md; developer-docs/testing-debugging-and-logs.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Structured Multi-Process Log Stream. No new effect authority.

### UI layout and interaction implementation — Structured logs

```text
Logs — captured host / Bench / site (or explicitly Bench-wide)
Source [web / worker …]   Observed severity [All ▾]   [Hide static assets]
[Pause] [Resume] [Skip to tail…]    cursor/generation | gap/partial status
INFO  web-A       ...     (severity text + theme color)
ERROR worker-A    ...     [Verified source link if proven]
```
Use existing `FrappeLogStreamer` and core traceback link helpers; keep one stream owner and native output/detail presentation. Filters affect display, not cursor/read scope. Apply B17 4 streams, 64 KiB chunk/tail and 1 MiB redacted ring. Rotate/truncate by actual identity, decode split UTF-8, track actual bytes read, redact before retention. Optional correlation explicitly opt in, never starts recorder automatically. Close releases owned watcher/timer/descriptor, not Bench process; no unbounded catch-up or implicit export.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/log_streamer.ts`, `typescript/src/views/log_streamer_core.ts`, `typescript/test/testDebugLogLifecycle.test.ts`. No new source path is authorized.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/views/log_streamer.ts | scoped MODIFY / retain if already sufficient | C22 | F065 only: C22 owned bounded stream lifecycle/redacted output only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/log_streamer_core.ts | scoped MODIFY / retain if already sufficient | C22 | F065 only: incremental framing/redaction/bounded queue only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/testDebugLogLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | F065 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F065 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F065 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F065` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F063 -->

## 79 — I-F063: Merged Effective Schema View

Prerequisite: I-F065. Components: C21 C07 C18 C12 C22 C23 C20.  Resource budgets: B03 B04 B05 B06 B07 B08 B09 B10 B13 B14 B15 B16 B17 B18 B19 B20 B21 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_semantic_queries.py` | 21 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/doctypeInspector.test.ts` | 43 |
| `typescript/test/sqliteIndexProjection.test.ts` | 1 |


### RINT-01 — one reachable DocType Inspector and closed read route (RA-10)

Register `frappe-vscode.openDocTypeInspector` at activation through C21's `doctype_inspector.ts` owner, one contributed command reachable from command palette/source JSON/controller context and F015 tree context menu; contribute editor/context and view/item/context only for appropriate source/qualified DocType row. Runtime resolve actual indexed owner from current source URI/range or host-issued qualified tree node; no first-by-name match. If ambiguous show qualified candidates or unknown, no automatic site switch. One reusable Inspector panel (`frappe.doctypeInspector`) with current context and one C20 session, not one per tab. Reuse existing graph panel until F070 cutover; no duplicate graph provider. Capture exact selected qualified root/app/DocType and source/overlay revision with optional separately observed site (not live permission), same across Fields/Hooks/Files/Tests/Graph. `F063` owns common selection, filters, accessibility and panel lifecycle; child queries delegated to existing owners. All five tabs available as presentation; Graph uses existing guarded bounded graph/list read where qualified, explicitly partial/unavailable otherwise pending F070; do not falsely pass C007 or claim integrated graph completion. F069 explicit compare remains unavailable until owner. F063 acceptance runs source views and integration interfaces now; rejoin C001/C007/C009/C010/C011/C012 at F069/F070/I-FINAL with actual later feature. Tests uses same native F045/F047/F048/F064 owner/status, never starts run on tab open; navigation to exact source and native Testing reveal, explicit delegated run/debug only with actual selected identity, site/profile/isolation and new confirmation. No new runner or imported dynamic application code.

Read-only C02/C03 route `frappe/doctypeInspector` (selected new internal method, not public MCP tool). Request exact `{context: current connection-bound capture identity, target: qualified source node key, tab: 'fields'|'hooks'|'files', projection: per-tab closed enum, filter?: bounded text, cursor?: opaque token}`; reject extra keys, arbitrary paths, unsupported tab/projection, stale identity or mismatch; actual server derives authorized root/epoch from session and verifies target/overlay via shared C05 capture. Fields projection `base|effective|comparison` delegates C07 effective schema/field roles and SIDX normalized rows; preserve order, additions/removals, missing vs null, provenance, unknown conflicts. Hooks `chain` delegates F062 established shared chain (not total invented runtime order). Files `related` delegates F015/F041 indexed artifact/semantic links including absent vs unknown. Tests is host projection directly from native test owner, not Python request; Graph delegates existing `frappe/doctypeGraph` guarded typed target and bounded pages (no second graph route). Response `{generation, target, sourceRevision, coverage, items, nextCursor?, counts?}` with per-tab typed row unions: field `{fieldKey, name, label, fieldType, options, required, presence, base/effective changed properties, source locators, evidence}` (base/effective only as projection requires), hook `{role,event,registration,definition,orderingState,source locators,evidence}`, file `{artifactKey,kind,app,locator,availability,evidence}`. No full file text, raw arbitrary metadata, live records or credentials. Exact primitive/null/unknown distinction; reject invalid DTO. Source locators carry authorized typed URI/range/provenance/revision, render as host action tokens. SIDX-01 read lease per page, B06/B08/B09/B10/B21, no full merge materialization across workspace. On tab/context change cancel previous read, compare exact request/selection/generation before rendering; same-context filter may persist; different context clears. Panel open/tab switch/refresh never calls live bridge, mutate schema, create missing file or run test. No generic query method taking SQL or path. `lsp_server.py` explicit feature decorator maps route to C03 authorization/capture and C07 query; `queries.py` owns implementation, host client decoder in existing C02 protocol, `extension.ts` activation, `tree_view_helper.ts` typed tree selection, package manifest commands/menu, existing Tests owner narrow reveal adapter only if required. Exact new path admissions below. Test actual stdio route using existing `python/tests/test_server.py` handshake helpers, actual registered host provider with production handlers, two same-name DocTypes and delayed response. Native installed qualification requires real source editor/tree entry and keyboard tab/Testing/Graph access, no mocked capability substituted.

```mermaid
flowchart TD
  S[Source JSON / controller] --> I[Single Inspector command]
  T[Native Explorer qualified node] --> I
  I --> C[Current selected DocType and C20 session]
  C --> F[Fields / Hooks / Files C02 read route]
  C --> N[Tests native controller]
  C --> G[Graph existing shared route]
  F --> Q[C03 authorization and C07 query on C05 lease]
  G --> Q
  C --> L[Explicit compare only after F069]
```

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Register one Inspector command/panel owner and disposal |
| `package.json` | PACKAGE | Exact Inspector command, native source/tree menu contribution |
| `typescript/src/tree_view_helper.ts` | C02/C18 | Existing Explorer qualified node and source resolution routing |
| `typescript/src/common/protocol.ts` | C02 | Closed Inspector request/response and cancellation decoding |
| `python/lsp_server.py` | C03 | Explicit static frappe/doctypeInspector route only |
| `typescript/src/testing/frappeTestController.ts` | C22 | Existing test identity/status/reveal delegation only; no run owner changes |
| `python/tests/test_server.py` | VERIFY | Actual stdio route integration fixture and authorization/currentness test |
| `typescript/test/doctypeInspector.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F063-01** — `typescript/test/doctypeInspector.test.ts` / `RINT-F063-01`. Fixture: Invoke actual openDocTypeInspector from native Explorer and schema JSON/controller, same qualified Invoice and same-name other app; visit five tabs Expected: One panel/identity, Fields/Hooks/Files use actual typed read route, Tests same native item, graph qualified existing read or explicitly unavailable pending F070, compare disabled pending F069; no live request; same context/range; stale response cannot change selection. Command: `node --test --test-name-pattern="^RINT-F063-01$" typescript/test/doctypeInspector.test.ts`.
- **RINT-F063-02** — `typescript/test/doctypeInspector.test.ts` / `RINT-F063-02`. Fixture: Forge create schema, run test, read foreign site, arbitrary source path from actual Inspector message; click qualified Tests reveal Expected: No unauthorized operation or automatic run; one native reveal of exact test identity; run/debug requires separate confirmed action through original owner; labels inert and keyboard/focus preserved. Command: `node --test --test-name-pattern="^RINT-F063-02$" typescript/test/doctypeInspector.test.ts`.
- **RINT-F063-PY01** — `python/tests/test_server.py` / `TestLspServerEndToEnd::test_rint_f063_py01`. Fixture: Actual stdio initialized server with RB04 source fixtures; fields/base/effective/comparison, hooks chain, files related, ambiguous node and overlay edit Expected: Actual frappe/doctypeInspector handler registered; exact qualified rows/order/null/provenance, bounded page and generation; invalid tab/target rejected, zero live adapter calls. Command: `python -m pytest -q python/tests/test_server.py::TestLspServerEndToEnd::test_rint_f063_py01`.

Bind all 29 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Five tabs use same capture/query owner: Fields effective schema, Hooks ordered relevant chains, Files exact selected source/related locators, Tests native owner projection, Graph selected relation expansion. No full schema/DTO or implicit live acquisition. Keep reconstructed wireframe and exact C001–C012. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T44 — `typescript/test/sqliteIndexProjection.test.ts::inspector_all_tabs_queries`**

Fixture: DocType with base/effective fields, hooks, files, tests, graph, opaque provenance; site change

Assert: Same five approved tabs share query owner, lazy selected data and explicit live comparison only; no full-schema map, no cross-context leak.

Preserves: F063,C001–C012,UI acceptance. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `typescript/test/sqliteIndexProjection.test.ts` | VERIFY | SCOPED MODIFY exact SIDX test cases SIDX-T44 only; all NOT_RUN until execution. |

**Feature F063 — Merged Effective Schema View**

Existing status: PARTIAL. Existing source evidence: python/frappe_engine/schema_merger.py: SchemaMerger.get_effective_doctype merges source schema; python/frappe_engine/schema_compressor.py: compress_doctype_schema exposes provenance; python/mcp_protocol.py: _tool_get_effective_doctype; python/frappe_engine/bench_graph.py: get_doctype_graph summarizes custom fields.

Gap to close (verify actual checkout): Static effective schema and provenance exist; no dedicated complete schema field/provenance view and no guarantee of live runtime DB state.

Approved scope: Split — effective schema dependency; view deferred.

Required result: Show base/effective schema diff with Custom Field/Property Setter provenance. Additive r0.1.1 requirements: RF-P02-C001: Provide one unified read-only DocType Inspector under F063, reachable from source context or F015; five views Fields, Hooks, Files, Tests, Graph share the same selected DocType and captured source/bench/site context. Do not duplicate semantic providers or build independent editing screens. RF-P02-C002: Search and inspect base/effective field name, label, type, options, required and applicable metadata, child table and Dynamic Link relationships; distinguish static declarations from live permissions, show source provenance and uncertainty. RF-P02-C003: Show field-level additions, overrides, removed/changed fields and order changes with Custom Field/Property Setter source provenance, exact app/order qualification and missing/null distinction. Effective source projection and live database comparison are separate labeled views/states; live data only through authorized F069. RF-P02-C004: Display controller inheritance and override contributors, doc_events including wildcard/tuple registrations, parent/child form handlers and source permission hook context where established. Distinguish static candidates from site-qualified order; navigate exact registration and definition. No effective ACL claim. RF-P02-C005: Show existing schema/controller/form/list/dashboard/test and related source artifacts identified by F015/F041, with kind, app and path; open actual authorized location. Missing artifacts are labeled absent/unknown, not generated. RF-P02-C006: Show linked discovered tests and actual run status where available; reveal in native Testing view and delegate run/debug to existing qualified actions with explicit context and authorization. No new test runner or inferred execution. RF-P02-C007: Reuse F070 relationship projection for incoming/outgoing Link, Table, Dynamic Link and separately labeled dashboard/nonstandard edges; navigate verified nodes and edge provenance; bounded focus/filter and accessible list alternative. RF-P02-C008: Every source-backed row exposes source kind, app/path and exact location where established, selected source revision or acquisition state; native Desk links are distinct from editor links, site-qualified and user initiated. RF-P02-C009: Inspector works without live site; clearly label source-only, qualified live, incomplete, denied, canceled and stale results. F069 live acquisition is explicit, permissioned and bounded, never an automatic query on opening/tab switch. RF-P02-C010: Provide keyboard-selectable labeled tabs, meaningful focus order/return, searchable tables, breadcrumbs, theme/high contrast tokens, loading/empty/partial/error states and accessible graph equivalent. Preserve filter context only within same qualified DocType. RF-P02-C011: Apply existing P19/CRC capture and invalidation obligations; bounded pagination/search and cancellation, no retained obsolete full projection; distinguish unsaved source overlays from saved/live observations, release resources on disposal. RF-P02-C012: No schema/record mutation, builders, live script editors, migration, auto-sync or implicit run; only deliberate navigation and separately authorized existing test or native Desk actions. Treat metadata as untrusted text; apply CSP and scope checks.

Negative/edge cases: Null vs missing; reorder; conflicting customizations; unknown installed apps; no live equality claim. Additional explicit edge/negative acceptance: RF-P02-C001: Open same-name DocTypes in two apps/sites; switch context while a view loads → No cross-context mixing; selection changes explicitly and obsolete responses cannot publish RF-P02-C002: Unknown Dynamic Link selector, duplicate field name, malformed metadata → Unknown/partial or conflict reported; no invented target or field RF-P02-C003: Unknown installed-app order, conflicting setters, stale or denied site metadata → Mark uncertainty/conflict; no effective or live parity claim, no write RF-P02-C004: Dynamic handler, conflicting overrides, unavailable app order → Ambiguity visible; no false runtime ordering or permission claim RF-P02-C005: Missing controller, duplicate basename, external path/symlink → No invented file, no unauthorized navigation or file creation RF-P02-C006: Test file exists but discovery failed; stale run from another site; cancel run → No false test result, no run from inspection, stale result isolated RF-P02-C007: Cycle, unknown dynamic target, huge graph or inaccessible node → Bounded rendering, explicit unknown, no unqualified edge or unauthorized navigation RF-P02-C008: Stale file, missing URL, unauthorized path or remote target → Explain blocked navigation; do not fall back to wrong file/site RF-P02-C009: No site, revoked permission or switch site while live request is pending → No hidden request or old-site data publication; explicit state RF-P02-C010: Error/empty tab, large graph, changing context or closing view → No focus trap, stale results or filter leakage; error/unknown distinct RF-P02-C011: Stress repeated tab/site changes and disposal on large ERPNext corpus → Measure applicable P22/CRC budgets; no unbounded projection or late response after disposal RF-P02-C012: Forge webview message to create DocType, apply schema, run test or read another site → Reject unrecognized/unauthorized action, no mutation or disclosure

**Implementation contract — apply this exact approved behavior to the existing owners:**

Implement only the approved RF-P02-C001–C012 read-only unified Inspector contract as a projection; no new semantic owner. C21 coordinates one captured DocType identity (root/app/DocType, source revision/overlay and optional site observation), common selection and per-context filter state across Fields, Hooks, Files, Tests, Graph. Entry from F015 or source; no implicit site switch or live acquisition. Fields uses F019/schema merger and approved field facts, base and source-effective comparison with exact Custom Field/Property Setter provenance, presence (missing vs explicit null), additions/removals, values and order; do not infer merge precedence when app order unresolved or declare live parity. Keep declared required/type/options/label and child/Dynamic Link ownership distinct from permission or effective runtime. Hooks delegates F062, Files F015/F041, Tests F045 (actual discovery/status) and explicit actions F047/F048/F064, Graph F070; no duplicated provider or independent runner. Live diff F069 only after explicit authorized action, no automatic query on open/tab/refresh. Source-only, qualified live, incomplete, denied, canceled, stale, loading, empty and error distinct; late/old-context data rejected. Each row carries source kind, app/path/range where established and revision/acquisition receipt. Editor and native Desk links distinct. No fabricated files/test status/relationship, live edits, schema builders, migration, sync or automatic effect. B06 paging including list alternative; B07 graph owner bounds; B08/B09 view leases and memory, B10 closed ingress and CSP, B13 only explicit live reads, B21 static responsiveness, B30 disposal. P19/CRC capture/invalidation and overlays unchanged. Keyboard tabs/focus return, breadcrumbs, theme/high contrast, accessible graph equivalent and search; no cross-context filter leakage. Existing tests must be revealed, and run/debug requires a separate qualified action; opening Tests never starts execution.

Owner C21; collaborators C07 C18 C12 C22 C23 C20; Technical verification requirements G01 G02 G03 G07 G08 G11 G12 G13 G14 G16 G17. 33 parents; 29 scenario families. Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Merged Effective Schema View. No new effect authority. Tests and live comparison delegate; integrated live route verified with F069 and final gate, not new engine.

### Inspector complete feature contract

### F063 — Unified read-only DocType Inspector

RF-P02 r0.1.1 candidate clarification; no implementation or target component design. Owner F063 remains original feature identity.

#### Scope integration

| Existing feature | Product responsibility (unchanged ownership) |
|---|---|
| F063 | Unified inspector, Fields and base/effective comparison; coherent context and read-only boundary |
| F015 | Existing app/DocType/source artifact discovery for Files and entry point |
| F019 | Qualified field/child/Dynamic Link metadata and field roles |
| F041 | Verified source definition/reference navigation |
| F045 | Existing native test discovery and reveal; F047/F048/F064 handle authorized run/status/debug |
| F062 | Source-backed controller/hook/event chain for Hooks |
| F069 | Explicit authorized live metadata comparison; never implied by source projection |
| F070 | Relationship graph and accessible list projection; no duplicate graph provider |

#### Views and acceptance

##### RF-P02-C001 — Single inspector entry point

Provide one unified read-only DocType Inspector under F063, reachable from source context or F015; five views Fields, Hooks, Files, Tests, Graph share the same selected DocType and captured source/bench/site context. Do not duplicate semantic providers or build independent editing screens.

- `RF-P02-C001-A`: Open Sales Invoice from tree and JSON; visit all five tabs. Oracle: Same qualified DocType identity and source context; source and site remain unchanged.
- `RF-P02-C001-B`: Open same-name DocTypes in two apps/sites; switch context while a view loads. Oracle: No cross-context mixing; selection changes explicitly and obsolete responses cannot publish.

##### RF-P02-C002 — Fields view

Search and inspect base/effective field name, label, type, options, required and applicable metadata, child table and Dynamic Link relationships; distinguish static declarations from live permissions, show source provenance and uncertainty.

- `RF-P02-C002-A`: Inspect Customer and Sales Invoice child table fields with known selectors. Oracle: Exact metadata and navigable source; child owner and known target correctly distinguished.
- `RF-P02-C002-B`: Unknown Dynamic Link selector, duplicate field name, malformed metadata. Oracle: Unknown/partial or conflict reported; no invented target or field.

##### RF-P02-C003 — Base/effective comparison

Show field-level additions, overrides, removed/changed fields and order changes with Custom Field/Property Setter source provenance, exact app/order qualification and missing/null distinction. Effective source projection and live database comparison are separate labeled views/states; live data only through authorized F069.

- `RF-P02-C003-A`: Fixture adds a field, overrides label and changes order; compare base and source-effective. Oracle: Exact diff and contributing source links; live equality not inferred.
- `RF-P02-C003-B`: Unknown installed-app order, conflicting setters, stale or denied site metadata. Oracle: Mark uncertainty/conflict; no effective or live parity claim, no write.

##### RF-P02-C004 — Hooks view

Display controller inheritance and override contributors, doc_events including wildcard/tuple registrations, parent/child form handlers and source permission hook context where established. Distinguish static candidates from site-qualified order; navigate exact registration and definition. No effective ACL claim.

- `RF-P02-C004-A`: Inspect ERPNext controller inheritance and matching wildcard registration. Oracle: Exact source chain with known/unknown ordering and independent source links.
- `RF-P02-C004-B`: Dynamic handler, conflicting overrides, unavailable app order. Oracle: Ambiguity visible; no false runtime ordering or permission claim.

##### RF-P02-C005 — Files view

Show existing schema/controller/form/list/dashboard/test and related source artifacts identified by F015/F041, with kind, app and path; open actual authorized location. Missing artifacts are labeled absent/unknown, not generated.

- `RF-P02-C005-A`: Inspect an app DocType with controller, JS and test files. Oracle: Existing qualified files listed and open correct ranges.
- `RF-P02-C005-B`: Missing controller, duplicate basename, external path/symlink. Oracle: No invented file, no unauthorized navigation or file creation.

##### RF-P02-C006 — Tests view

Show linked discovered tests and actual run status where available; reveal in native Testing view and delegate run/debug to existing qualified actions with explicit context and authorization. No new test runner or inferred execution.

- `RF-P02-C006-A`: Reveal an actual discovered Sales Invoice test and delegate run to native Testing. Oracle: Same test identity, captured site/profile; only observed results shown.
- `RF-P02-C006-B`: Test file exists but discovery failed; stale run from another site; cancel run. Oracle: No false test result, no run from inspection, stale result isolated.

##### RF-P02-C007 — Graph view

Reuse F070 relationship projection for incoming/outgoing Link, Table, Dynamic Link and separately labeled dashboard/nonstandard edges; navigate verified nodes and edge provenance; bounded focus/filter and accessible list alternative.

- `RF-P02-C007-A`: Show graph with known Link, child table, dashboard edge and reverse reference. Oracle: Edge kinds and direction match evidence, list and graph agree.
- `RF-P02-C007-B`: Cycle, unknown dynamic target, huge graph or inaccessible node. Oracle: Bounded rendering, explicit unknown, no unqualified edge or unauthorized navigation.

##### RF-P02-C008 — Provenance and navigation

Every source-backed row exposes source kind, app/path and exact location where established, selected source revision or acquisition state; native Desk links are distinct from editor links, site-qualified and user initiated.

- `RF-P02-C008-A`: Open exact field and hook declaration, then choose native Desk link. Oracle: Correct target and separate link intent; no implicit effect.
- `RF-P02-C008-B`: Stale file, missing URL, unauthorized path or remote target. Oracle: Explain blocked navigation; do not fall back to wrong file/site.

##### RF-P02-C009 — Source-only and live boundaries

Inspector works without live site; clearly label source-only, qualified live, incomplete, denied, canceled and stale results. F069 live acquisition is explicit, permissioned and bounded, never an automatic query on opening/tab switch.

- `RF-P02-C009-A`: Open offline workspace and later explicitly compare qualified site. Oracle: Source views work offline; live data appears only after authorized request.
- `RF-P02-C009-B`: No site, revoked permission or switch site while live request is pending. Oracle: No hidden request or old-site data publication; explicit state.

##### RF-P02-C010 — Accessibility and presentation

Provide keyboard-selectable labeled tabs, meaningful focus order/return, searchable tables, breadcrumbs, theme/high contrast tokens, loading/empty/partial/error states and accessible graph equivalent. Preserve filter context only within same qualified DocType.

- `RF-P02-C010-A`: Keyboard-only traverse tabs, filter fields, open link and return focus in high contrast. Oracle: All content/actions accessible; selection and focus clear.
- `RF-P02-C010-B`: Error/empty tab, large graph, changing context or closing view. Oracle: No focus trap, stale results or filter leakage; error/unknown distinct.

##### RF-P02-C011 — Currentness and resource bounds

Apply existing P19/CRC capture and invalidation obligations; bounded pagination/search and cancellation, no retained obsolete full projection; distinguish unsaved source overlays from saved/live observations, release resources on disposal.

- `RF-P02-C011-A`: Change a field in an unsaved overlay and then save/delete, with delayed prior response. Oracle: Correct captured revision or explicit stale state; bounded results and cancellation.
- `RF-P02-C011-B`: Stress repeated tab/site changes and disposal on large ERPNext corpus. Oracle: Measure applicable P22/CRC budgets; no unbounded projection or late response after disposal.

##### RF-P02-C012 — Read-only trust boundary

No schema/record mutation, builders, live script editors, migration, auto-sync or implicit run; only deliberate navigation and separately authorized existing test or native Desk actions. Treat metadata as untrusted text; apply CSP and scope checks.

- `RF-P02-C012-A`: Inspect malicious label/script-like metadata and use valid native Desk link. Oracle: Escaped text; correct link only on explicit action; no site/source writes.
- `RF-P02-C012-B`: Forge webview message to create DocType, apply schema, run test or read another site. Oracle: Reject unrecognized/unauthorized action, no mutation or disclosure.

#### Delivery boundary

All nine pre-existing F063 test category families remain mandatory. Split new requirements into atomic cases in owning detail phase; all tests NOT RUN. No runtime currentness, external authorization or equivalence proof claimed. Existing approved gates and F021/version blockers remain binding.


### UI layout and interaction implementation — Unified DocType Inspector / DocType Viewer

**Layout reconstruction from the approved F063 specification (RF-P02-C001–C012).** One read-only Inspector, reachable from qualified source context or F015. The five labels and common context are approved; exact spacing, icons and native presentation can adapt to VS Code rather than a pixel-fixed webview. Synthetic example, not a live record.

```text
DocType Inspector                                     [Refresh source]
Sales Invoice     ERPNext / Accounts     Standard
Root / app / DocType | selected site or Source only | revision / coverage
[Open authorized source] [Open Desk… (qualified)]
[Compare with site… (explicit; only when F069 is available)]

[ Fields ] [ Hooks ] [ Files ] [ Tests ] [ Graph ]

Fields        [Search field / label]   [Base | Source-effective | Compare]
Name           Label        Type       Options       Required   Provenance
customer       Customer     Link       Customer      Yes        base source
items          Items        Table      Sales Invoice Item  ...  base source
...            ...          ...        unknown       unknown    custom source

Selected row: declaring app/path/range, source revision, applicable metadata
Base → source-effective: additions / removals / overrides / order changes
Unknown/conflicting setter or unavailable app order: explicit partial state
```

```text
Hooks: controller + inheritance; override/mixin contributors; events/handlers;
       source registration and definition; ordered only when proven.
Files: kind | app | qualified path / exact location | observed presence.
Tests: discovered qualified native test IDs | observed run status;
       [Reveal in Testing] [Run / Debug…] (separate authorization).
Graph: incoming / outgoing typed relationships and accessible paged list;
       known targets, unresolved edges, field source; [Open source].
```

- Common header and one captured identity across all tabs: canonical host/root/app/DocType, source revision or unsaved overlay and optional site observation. Tab switch, open or ordinary source refresh performs no live read or test run. Keep per-context search/filter/focus state, not a global DocType-name key. Offline source views remain useful; do not invent live values.
- Fields display exact base/effective metadata and source provenance. Separate static required/type/options/label from live permissions; preserve missing vs explicit null, child owner, Dynamic Link selector uncertainty and conflicting/unknown merge order. No runtime ACL inference. Side-by-side source-effective versus live is F069 and only explicit authorized acquisition, not a tab load. Disable unavailable live compare with reason until F069 is qualified.
- Hooks delegates F062; Files uses F015/F041; Tests uses F045/F047/F048/F064, preserving native identities and captured execution context; Graph delegates F070 (checkpoint 80), not an independent data owner. At checkpoint 79 use a clearly unavailable Graph state for unqualified functionality, not fabricated results or early implementation. F070 later supplies the single shared graph/list. Navigation revalidates exact path/range; native Desk link is distinct from source navigation. No schema/record edit, builder, automatic run, writeback or sync.
- Support labeled keyboard tabs, search, clear focus/high contrast, breadcrumbs, focus return, paging and accessible graph equivalent. Explicit loading, empty, partial, unknown, conflict, denied, canceled, stale and error states; do not clear newer data with old response. B06–10/B13/B21/B30 and existing P19/CRC currentness remain in force. Render malicious metadata as inert text; forged mutation/test/live-read messages are rejected. No duplicated renderer-state index.

```mermaid
flowchart TD
    E[Source editor or App Explorer] --> I[One captured read-only Inspector]
    I --> F[Fields base and source effective]
    I --> H[Hooks existing chain]
    I --> A[Files existing source inventory]
    I --> T[Tests existing native Testing]
    I --> G[Graph existing relationship projection]
    F --> L{Explicit qualified live compare}
    L -->|Authorized when available| D[Separate live metadata diff]
    L -->|Unavailable or denied| X[Source only or explicit unknown]
    H --> N[Verified source navigation]
    A --> N
    G --> N
    T --> R[Separate explicit native run or debug]
    I --> Q[Explicit qualified native Desk link]
```
The complete C001–C012 contract and both A/B assertions remain immediately below in this checkpoint. This layout expresses those obligations and does not introduce a new design authority or new feature.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/doctype_inspector.ts`, `python/frappe_engine/queries.py`, `typescript/test/doctypeInspector.test.ts`, `python/tests/test_semantic_queries.py`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB04-F063-03` | Open Sales Invoice from tree then JSON; visit Fields Hooks Files Tests Graph | Same qualified identity/revision across tabs; zero live/effect calls |
| `RB04-F063-06` | Unknown selector, duplicate field, malformed field metadata (separate) | Unknown/conflict/partial, no invented field or target |
| `RB04-F063-08` | Dynamic handler, conflicting override and unavailable order | F062 partial/conflict shown; no runtime or ACL claim |
| `RB04-F063-12` | Discovery failed although test file exists; stale run B; cancel active run (separate) | No invented test status or auto run; stale isolated; cancellation distinct |
| `RB04-F063-14` | Cycle, unresolved selector, 201 nodes/1001 edges, denied node (separate) | Bounded B07 expansion, B06 accessible list, unknown explicit, no unauthorized edge navigation |
| `RB04-F063-17` | Offline open all tabs, then select authorized F069 live comparison on A | Source views independent; explicit live action only, labeled acquisition receipt |
| `RB04-F063-18` | No site, revoke permission before live read, switch site mid-read (separate) | No hidden read or stale publication; denied/canceled distinct |
| `RB04-F063-19` | Keyboard traverse all five tabs, filter Fields, open source and return focus high contrast | Labeled tabs, focus and selection clear, searchable tables and graph list equivalent |
| `RB04-F063-20` | Empty/error tab, huge graph, switch context and close | No focus trap, filter leakage or late update; empty distinct from unknown/error |
| `RB04-F063-21` | Unsaved label edit then save/delete; older reply delayed | Current overlay or explicit stale; saved/live separate, no late publication |
| `RB04-F063-22` | Pinned ERPNext corpus, 100 first-page requests after 5 warmups, 401 fields, 33 cursors, repeated tab/site and close | Measure B06/B08/B09/B10/B21 and inherited P22/CRC; actual retained bytes and leases bounded, no stale response |
| `RB04-F063-26` | Installed VSIX qualified disposable fixture, open Inspector five tabs, navigate source and native Desk explicitly | Observed exact same identity and read-only baseline, no implicit live/test run; independent before/after witness |
| `RB04-F063-29` | Filter field on A then open same DocType name B and return A | No cross-context filter state; within same qualified context retained only per existing view policy |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/views/doctype_inspector.ts | conditional CREATE or reuse existing owner | C21 | F063 only: read-only inspector projection and existing delegated routes, no engine/SQL/test execution. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F063 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/doctypeInspector.test.ts | conditional CREATE or reuse existing owner | VERIFY | F063 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F063 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/explorer-and-doctype-inspector.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F063 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F063 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F063` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F070 -->

## 80 — I-F070: Interactive DocType Relationship Graph

Prerequisite: I-F063. Components: C21 C07 C20.  Resource budgets: B03 B05 B06 B07 B08 B09 B10 B18 B20 B21 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_semantic_queries.py` | 6 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/doctypeInspector.test.ts` | 24 |
| `typescript/test/sqliteIndexProjection.test.ts` | 1 |


### RINT-01 — graph cutover and final Inspector graph acceptance

Existing `frappe-vscode.showDocTypeGraph` in `extension.ts`, Apps `openGraph` and graph panel `center`/`openPath` messages must all select the same qualified C21 graph projection. Keep existing public command ID; after this checkpoint it opens/focuses the unified Inspector Graph tab with the typed selection (no parallel standalone panel/retained old graph state). Reuse `doctype_graph_webview.ts` layout/accessible list renderer as the shared presentation, remove old standalone ownership once cut over; no duplicate graph/index/provider. `frappe/doctypeGraph` stays existing internal method; amend request to current typed source target + direction/kind/focus/cursor and response to bounded page with stable edge IDs, provenance/unknown, continuation and generation. C07 indexed reverse/forward edges with SIDX lease, B07 graph caps and B06 list alternative, no runtime Dynamic Link guesses. Earlier existing graph route from S03 remains guarded; this slice implements the final relationship view semantics, not a second IPC path. `extension.ts`, existing Apps provider, C02 tree helper/decoder, explicit LSP handler and C21 inspector/graph are admitted only for this cutover; rejoin exact C001/C007/C010/C011 and RB05 cases. Recenter uses host-issued target token, previous result cannot recreate closed panel. Source-only read, no site acquisition. No graph source duplication. Preserve existing F070 wireframe and source navigation/keyboard list equivalent.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Existing showDocTypeGraph command delegates unified Inspector Graph |
| `typescript/src/views/apps_webview.ts` | C18/C20 | Existing graph affordance delegates unified Inspector only |
| `typescript/src/tree_view_helper.ts` | C02/C18 | Existing graph typed bounded query routing |
| `typescript/src/common/protocol.ts` | C02 | Existing graph method qualified key/filter/continuation decoder |
| `python/lsp_server.py` | C03 | Existing frappe/doctypeGraph handler shared graph query cutover |
| `python/tests/test_server.py` | VERIFY | Real graph stdio route and page parity |
| `typescript/test/doctypeInspector.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F070-01** — `typescript/test/doctypeInspector.test.ts` / `RINT-F070-01`. Fixture: Invoke old showDocTypeGraph, Apps graph and Inspector Graph in actual host; navigate reverse/cycle/list and recenter while prior page blocked Expected: One Inspector Graph owner and shared route, no standalone duplicate panel; exact stable edge provenance; old page not published; same accessible list edges; no live acquisition. Command: `node --test --test-name-pattern="^RINT-F070-01$" typescript/test/doctypeInspector.test.ts`.
- **RINT-F070-PY01** — `python/tests/test_server.py` / `TestLspServerEndToEnd::test_rint_f070_py01`. Fixture: Actual stdio graph method with G0/Glarge, incoming/outgoing, current continuation and stale token Expected: One C07 bounded graph projection, same IDs and provenance as accessible list, cycles/unknown explicit, stale rejected, no DB live read. Command: `python -m pytest -q python/tests/test_server.py::TestLspServerEndToEnd::test_rint_f070_py01`.
- **RINT-F070-JOIN** — `typescript/test/doctypeInspector.test.ts` / `RINT-F070-JOIN`. Fixture: Inspector C001/C007/C010/C011/C012 + RB05-F070 cases Expected: All five tabs share context, actual graph/list qualified, no forged write/run/live request; rejoin later integrated C001-A and C007-A/B. Command: `node --test --test-name-pattern="^RINT-F070-JOIN$" typescript/test/doctypeInspector.test.ts`.

Bind all 19 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Forward/reverse edge joins and sound qualified effective relationships; B07 expansion/accessible list bounded, no graph-wide resident map. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T45 — `typescript/test/sqliteIndexProjection.test.ts::graph_expansion_memory`**

Fixture: Cycle, diamond, >200 nodes/1000 edges, high fanout; inaccessible target

Assert: Exact page expansion, B07/B06 and accessible list, proven/unknown edge counts, no graph-wide authority cap or retained entire graph.

Preserves: F070,B07. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `typescript/test/sqliteIndexProjection.test.ts` | VERIFY | SCOPED MODIFY exact SIDX test cases SIDX-T45 only; all NOT_RUN until execution. |

**Feature F070 — Interactive DocType Relationship Graph**

Existing status: COMPLETED. Existing source evidence: python/frappe_engine/bench_graph.py: get_doctype_graph; python/lsp_server.py: get_doctype_graph_handler; typescript/src/tree_view_helper.ts: getDocTypeGraph; typescript/src/views/doctype_graph_webview.ts: DocTypeGraphPanel.show; typescript/src/extension.ts: graph command resolves selected DocType.

Gap to close (verify actual checkout): Static Link/Table/Table MultiSelect edges and Dynamic Link default-based edges; unknown dynamic targets explicitly represented, not arbitrary runtime links.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Show incoming/outgoing Link/Table/Dynamic Link graph with verified provenance.

Negative/edge cases: Cycles; dynamic unknown target; large graph; stale response; keyboard and accessible fallback.

**Implementation contract — apply this exact approved behavior to the existing owners:**

C21 owns one graph projection, reusing C07 canonical facts and C20 presentation. F063 embeds the same projection, not a second index or graph provider. Capture qualified root/app/DocType, saved or overlay revision, selected context and generation. Node identity is canonical schema identity, not label; edges retain source, target (or unknown), declaring field/path/range, kind, direction and evidence state. Incoming is a reverse projection of the same facts, not a newly asserted relationship. Preserve Link, Table, Table MultiSelect and qualified Dynamic Link default-derived edges; a selector default can establish a declared candidate, not a runtime record target. Unknown selector remains an explicit unresolved edge; never enumerate arbitrary DocTypes as targets. Dashboard/nonstandard relationships remain separate evidence kinds. Preserve distinct field provenance for parallel edges; cycle/diamond traversal uses canonical visited identities and bounded frontier; self-loops are legitimate. Missing/ambiguous target does not imply no relation. Source-only operation uses existing schema/overlay facts; no live query, no app import, no inferred ACL. Graph and accessible paged list share filters and edge identity. Focus, search, recenter and expand retain captured context; selection/navigation revalidates source and authorized target, no fabricated paths. Apply B06/B07 (200 visible nodes, 1,000 visible edges, accessible list 200 items/1 MiB; whole-record boundaries; opaque current-generation continuation, 32 live/60s idle), B08–10, B21 and B30. Explicit partial counts/coverage; no graph-wide cap on source truth. A view change cancels obsolete layout/read work; drop late replies, hidden/disposed release heavy data/leases, no double listeners. Treat labels and closed messages as untrusted text, CSP and host scope check. Use B04 Inspector C007/C010/C011/C012 existing contracts unchanged.

Owner C21; collaborators C07 C20; Technical verification requirements G01 G02 G03 G08 G11 G12 G13 G14 G16 G17. 9 parents; 19 scenario families. Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Interactive DocType Relationship Graph. No new effect authority.

### UI layout and interaction implementation — Relationship graph and accessible list

```text
Sales Invoice — relationship projection / captured revision
[Incoming] [Outgoing] [Kind ▾] [Search] [Recenter] [Graph | List]
Incoming                          Focus                       Outgoing
Payment Entry ── Link ──────────> Sales Invoice ── customer/Link ──> Customer
                                              └── items/Table ───> Sales Invoice Item
                                              └── Dynamic Link ──> unresolved selector
Legend: Link / Table / Table MultiSelect / Dynamic Link / Dashboard (separate)
Selected edge: field/source/range; target evidence; direction; [Open source]
Coverage: visible / known / unknown     [Expand / continuation if qualified]
```
Existing `DocTypeGraphPanel.show` and render in frozen graph view use Incoming/Outgoing/Custom Only, Open .py/.js/.json and Reset View. Preserve qualified useful controls, route all to the one F070 projection and Inspector Graph. Source-backed node identity is canonical schema identity, not a displayed name; distinct parallel field edges, direction and provenance survive filtering. Recenter/expand traverses canonical visited nodes and bounded frontier; cycles/self-loops valid, unknown selector never expands guessed targets. List and graph share exact filter/selection/provenance, keyboard focus and source links. B07 200 visible nodes/1000 edges per expansion; B06 200 records/1 MiB list page, 32 cursors/60 s. Explicit partial/unknown counts; do not cap source truth. No live reads, duplicate graph index or guessed permissions. Cancel obsolete layout/read work; release heavy DTOs on hide/dispose, retain actual workers until exit. Qualified source open only, no raw path dispatch or app import.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/doctype_inspector.ts`, `typescript/src/views/doctype_graph_webview.ts`, `python/frappe_engine/queries.py`, `typescript/test/doctypeInspector.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB05-F070-01` | G0: root Invoice with literal customer Link, items Table, tags Table MultiSelect; inspect both directions | Three distinct outgoing field edges and reverse views share exact provenance and direction; no effects. |
| `RB05-F070-05` | G0 variant default refers to ambiguous same-name Customer in two roots or missing schema | Partial/ambiguous target explicit; no unauthorized node navigation or fabricated relation. |
| `RB05-F070-09` | Filter Table, search Item, recenter and expand from keyboard; switch to accessible list | Same filtered edges and source links; focus returns and keyboard commands labeled; no write or query. |
| `RB05-F070-10` | Loading, complete-empty, partial unknown, error, canceled each independent | Distinct status; unknown/partial never shown as complete no-relations; focus not trapped. |
| `RB05-F070-13` | Pause A generation read, change to B context or overlay r2, then release A | Old response cannot publish; current filter/identity preserved only for same context. |
| `RB05-F070-17` | Hide/dispose during layout, reopen repeatedly; attempt 9 views and 3 replaceable reads | B08/09/30 limits, cancel obsolete work, release leases and heavy data; no late output, listeners not accumulated; track actual retained bytes. |
| `RB05-F070-19` | Installed VSIX and disposable qualified multi-app DocType fixture G0; inspect source ranges from tree and Inspector | Independent schema/overlay declarations match graph and accessible list; default-derived/unknown distinct, no invented runtime links; zero site reads/writes. |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/views/doctype_inspector.ts | conditional CREATE or reuse existing owner | C21 | F070 only: read-only inspector projection and existing delegated routes, no engine/SQL/test execution. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F070 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/doctypeInspector.test.ts | conditional CREATE or reuse existing owner | VERIFY | F070 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F070 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/doctype_graph_webview.ts | scoped MODIFY / retain if already sufficient | C21 | F070 only: bounded renderer and shared graph messages only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/explorer-and-doctype-inspector.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F070 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F070 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F070` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F077 -->

## 81 — I-F077: Report source explorer and coding assistance

Prerequisite: I-F070. Components: C26 C07 C18 C12 C21.  Resource budgets: B03 B04 B05 B06 B07 B08 B09 B14 B15 B18 B21 B24 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 11 |
| `typescript/test/doctypeInspector.test.ts` | 24 |


### SIDX-01 — index consumer constraint

Selected report metadata and source associations, B27 fallback; no full reports index. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F077 — Report source explorer and coding assistance**

Existing status: NOT PRESENT AS DISTINCT APPROVED FEATURE. Existing source evidence: ERPNext general_ledger.js:4–45 and general_ledger.py:28–55; Frappe desk/query_report.py:95–184,247–328; W12

Gap to close (verify actual checkout): Cross-artifact report filter/backend source relationship and source-assisted editing is independent of generic DocType navigation; native Report form/run remains Desk responsibility.

Approved scope: No prior separate feature identity; candidate only.

Required result: Open existing General Ledger source metadata, JS filters and Python execute; navigate a proven filter role to consumption and open native Desk report only on request. Additive r0.1.1 requirements: RF-P02-C031: Correlate existing report JSON, JS filter definitions, Python execute/SQL and related source/test metadata, distinguish dynamic filters and prepared report; source snippet/companion code only qualified for existing report; open native Desk for creation and actual run.

Negative/edge cases: Missing backend, dynamic filters, Script vs Query Report, disabled or permission denied report, large source, malformed metadata; no false certainty or live query execution. Additional explicit edge/negative acceptance: RF-P02-C031: Query/Script Report mismatch, dynamic filter or inaccessible site → Unknown or denied; no duplicate builder/runner or unsupported claim

**Implementation contract — apply this exact approved behavior to the existing owners:**

C26 owns the source report projection using C07 facts, C18 explorer, C12 editor and C21 detail view. Use F015 source inventory, F041 exact semantic references, F016 native link, A02 proven-versus-candidate distinction and B04 report CodeLens. Identity captures root/app/module/report artifact/type and revision, plus separately qualified site context; duplicate report names must not merge. Correlate actual report JSON, JS filter definitions and Python execute or SQL source appropriate to declared report type, related source/test metadata and exact ranges. Extract literal filter names, types and required flags, qualified defaults and known consumption via proven dictionary keys/attribute or parameter roles; dynamic names, unresolved alias, indirect call, unknown grammar or incomplete source remain unknown/candidate. Preserve no-filter distinct from unknown. A Script Report missing Python is incomplete; Query Report can use actual declared SQL without invented Python; mismatched metadata and backend must not generate confident targets. Prepared-report flag is source metadata, not evidence of a generated result or execution. Disabled report remains inspectable where source authorized; native access permission and existence remain separate and qualified, never inferred from static metadata. Ordinary source assistance only for selected existing report and qualified source role; preview explicit insertion against current revision, apply through existing editor guard, no automatic companion file creation, no report metadata mutation, execution, SQL evaluation or site query. No arbitrary SQL, no filter dashboard or report builder. Native Desk report creation/run only explicit F016 qualified navigation, not an embedded runner; deny wrong site, unknown route/permission when required, never bypass or silently switch. Browser dispatch is not report success; huge results, timeout and prepared output are native-owned, no result ingestion. B06/B08–10/B21/B30 apply to static source projections; no new effect budgets. RF-P02-C031 and PX-13 retained; no new diagnostic predicates.

Owner C26; collaborators C07 C18 C12 C21; Technical verification requirements G01 G02 G03 G07 G08 G11 G12 G13 G14 G16 G17. 13 parents; 22 scenario families. Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/explorer-and-doctype-inspector.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Report source explorer and coding assistance. No new effect authority.

### UI layout and interaction implementation — Report source detail

```text
Report — qualified app/module/name/type/revision
Source artifacts: metadata JSON | JS filters | actual Python or SQL | tests
Filters: name | type | required | qualified default | proven consumption source
Unknown/dynamic filter or missing backend: explicit partial
[Open source] [Open native Desk report… (qualified)]
```
Native tree/search or focused existing detail, not an embedded report runner/builder. Report name alone is not identity; separate duplicate names by app/root/type. Prepared and disabled flags are source metadata only. Source assistance uses guarded explicit editor insertion, not automatic companion-file creation. No SQL/report execution on display or source navigation; native Desk route distinct.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/doctype_inspector.ts`, `typescript/test/doctypeInspector.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB05-F077-01` | Rscript fixture report JSON, JS literal company filter, Python filters.get("company") and test file | Exact qualified artifact and filter identities, required/type values and source ranges; no report run. |
| `RB05-F077-05` | Script metadata but backend file absent | Partial missing backend, no fabricated path or Python file, no automatic scaffold. |
| `RB05-F077-10` | Disabled metadata or fake site adapter returns denied; source authorized | Read-only source still visible; native capability/permission denied not inferred from source; no bypass/run. |
| `RB05-F077-11` | Malformed JSON, duplicate field names or unsupported required/type values | Typed partial/error or conflict, no silent normalized value or incorrect navigation. |
| `RB05-F077-12` | Rduplicate same report name in two app roots; change selected context A→B | Distinct artifact identities, selected provenance correct; late A discarded, no merged filter roles. |
| `RB05-F077-15` | Native tree or QuickPick search, open report JSON/JS/Python/test via keyboard | Only actual artifacts, correct focus return and source links; no builder/runner UI. |
| `RB05-F077-16` | Loading, empty, partial, error, canceled independently; switch site during delayed page | Distinct states; current generation only, no focus trap, stale page discarded. |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/source_catalogs.py | conditional CREATE or reuse existing owner | C26 | F077 only: C26 source-only report/translation catalogue for this feature. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_source_catalogs.py | conditional CREATE or reuse existing owner | VERIFY | F077 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/doctype_inspector.ts | conditional CREATE or reuse existing owner | C21 | F077 only: read-only inspector projection and existing delegated routes, no engine/SQL/test execution. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F077 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/doctypeInspector.test.ts | conditional CREATE or reuse existing owner | VERIFY | F077 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F077 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F077 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F077 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F077 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/explorer-and-doctype-inspector.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F077 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F077 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F077` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F066 -->

## 82 — I-F066: Site-Connected Scratchpad / VS Code Notebook (`.frappenb`)

Prerequisite: I-F077. Components: C23 C15 C07 C16 C20.  Resource budgets: B03 B05 B06 B07 B08 B09 B10 B13 B14 B15 B16 B18 B19 B20 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_live_site.py` | 6 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/siteWorkbench.test.ts` | 23 |


### RINT-01 — native .frappenb registration and qualified transport (RA-11)

Baseline `getDocumentSelector` includes Python notebook cells but `package.json` has no notebook contribution, and `activate` has no serializer/controller. Register one `vscode.workspace.registerNotebookSerializer('frappe-vscode.notebook', serializer, {transientOutputs:true})`, `vscode.notebooks.createNotebookController('frappe-vscode.notebook.controller','frappe-vscode.notebook',...)` in existing `site_workbench.ts` owner via `activate`; contribute `notebooks` type `frappe-vscode.notebook`, selector filenamePattern `*.frappenb`, one new command `frappe-vscode.newSiteNotebook` for explicit new scratchpad (native open existing authorized document otherwise). Native API exact availability at min host must qualify; no assumed generic Python kernel or new dependency. Preserve notebook format cell identity/order/language/source via closed versioned JSON (new chosen v1 format `{version:1,cells:[{id,language,source}]}`; unique stable nonempty IDs, supported language python for execution, retain unsupported cell text but disable execute; malformed or unknown version cannot overwrite original; no output or context/credential persisted; cell metadata contains stable ID only). Decode bounded validated bytes, reject invalid shapes, preserve source exact strings/newlines, serialize only cells, source and IDs; no implicit execution/save, no source content in static DB or logs, never serialize execution result. Use native notebook URI authorized workspace, actual cell handle, current document version and digest. No run-all expansion: execute handler accepts exactly one explicitly selected cell, multi-cell native request rejects with clear single-cell requirement; no hidden dependency/previous cells. Controller execution handle created only for admitted cell, cancellation token linked to real operation, terminal status separately attributed. Native close/controller dispose cancel read projections, retire output/handles; active effect remains owned until actual exit. Unsupported host/site/interpreter/permission blocks and no local fallback. No implicit persistent globals.

Shared C23/C15/C16 live transport for F066, F067, F069 and F080 (static F068 explicitly excluded). Use existing C02 private host-language-client connection and C03 composition only as a named request adapter; no generic RPC, arbitrary SQL/HTTP URL or reuse of MCP `allowBenchExecution` as authority. Existing `BenchBridge.inspect_live_customizations` and `run_frappe_tests` (bench_bridge.py) are opt-in limited subprocess operations; not proof of principal-bound notebook execution, permission-aware list or HTTP. Reuse safe discovery/qualified runner pieces only after checking exact actual effect and credential model; never call `_HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT` as general live query, `get_all` as permission fallback, or fallback to `sys.executable`. C15 `live_site.py` is the sole live adapter owner under existing approved architecture; C16 host admission owns preview, fresh exact intent, one-use confirmation, conflict lease; C03 validates authenticated/private qualified host connection, actual canonical root/session/epoch and active capability/authorization generation independently before dispatch. If private connection/principal/authorization/effect proof is unavailable, disable live operation; no claim that a JSON field, workspace trust, renderer message, MCP token or LSP session alone grants authority. Use existing qualified secret broker or request-local secret handling only; if no safe channel exists, withhold. Never send plaintext credential in renderer DTO or logs/URL; C15 acquires credential bound to actual site/principal from qualified broker, redacts before retention. Any new native transport not qualified is blocked, not a silent fallback.

Closed named methods added only in owning checkpoint: `frappe/siteWorkbench/executeCell` (F066); `frappe/siteWorkbench/peekRecords` (F067); `frappe/siteWorkbench/compareMetadata` (F069); `frappe/siteWorkbench/sendEndpoint` (F080). Each named method uses a closed two-phase union, not a generic admission RPC. `prepare` accepts exactly `{phase:"prepare",intentId,context:{host,root,site,principalRef,epoch,authorizationGeneration},capabilityId,sourceRevision,payload}` from the qualified private C02 host connection, only after explicit user initiation of preview. C03/C15 compare context to the independently authorized connection/session and qualified capability; validate exact operation schema and canonical reviewed payload digest (including source digest, field/order or endpoint/body as applicable). Prepare does not execute, acquire live rows or fetch remote content, or reserve a mutation lease. Return a bounded opaque single-use ticket bound to connection, method, intent, exact digest, canonical site/principal, capability and authorization generation; retain only the digest and necessary active proof, not a duplicate raw payload. The host C16 displays the exact prepared target/effect/args, obtains fresh explicit confirmation and reserves the actual effect/read lease at dispatch. `dispatch` accepts the same exact envelope with `phase:"dispatch"` and ticket; C03 recomputes digest, checks unchanged capability/currentness and ticket identity against server-side pending proof, atomically consumes ticket before dispatch and delegates to C15. Reject no ticket, mismatch, foreign connection, replay or expired/revoked/cancelled proof before any adapter call. Only one pending prepared intent per active view/cell owner, included in existing B08/B10/B20 bounds; superseding preview, context/revision/trust change, disconnect, cancel or view disposal revoke ticket; never queue or restore it. C16 retains confirmation receipt privately, never accepts renderer-generated confirmation or exposes ticket to renderer. The private connection and trusted host admission must actually qualify; the ticket alone is not a credential or independent proof of user approval. C03/C15 independently establish actual principal, scope and permission, and reject if any independently qualified admission binding is unavailable. Host checks actual unsaved source/cell revision immediately before dispatch; server verifies admitted source identity/digest, never treats saved disk as proof of the unsaved cell. No second service or public MCP route. No durable intent/credential storage; bounded active/terminal redacted receipts per B14/B19/B20. Capture user input in host preview, revalidate right before dispatch, no work on panel open/reconnect, no repeat on cancel/error. Response closed `{intentId, contextGeneration, status, effectStatus, coverage, result?, nextCursor?}`; status `rejected|busy|unsupported|denied|stale|cancelled-before-dispatch|complete|partial|failed|indeterminate` with actual reason; effect status independently observed not inferred from HTTP/exit. C02 separates terminal receipt from stale view publication. Release leases only at actual exit; cancel via real transport token, no automatic retry/rollback. B10 256 KiB request, B18 100 rows/1 MiB page or streamed endpoint cap, B13 qualified reads 2 host/1 site (30s only bounded metadata), B14 4 finite effects/host 1 potential mutation per Bench, B16 64 KiB stream chunks/1 MiB redacted operation/4 MiB aggregate, B19 and B30. Do not introduce a second queue, live server, MCP surface or effect bypass; static SQLite never stores live results. F066 payload exact `{notebookUri,cellId,language:'python',source,sourceDigest,documentVersion}` from actual native cell, classified arbitrary potentially mutating code, no `eval`/shell interpolation or false read-only claim. Run with qualified isolated per-request developer adapter only, exact actual interpreter/principal/site binding. Results bounded inert text/structured data, no HTML/JS/network rendering, no implicit outputs persistence. All current B08 fixtures and original F066 gates preserved; integration tests must traverse actual serializer/controller, command registration, C02 client and explicit C03 method to real C15 admission (synthetic qualified adapter for deterministic tests; real principal/kernel/effect qualification separately). No actual notebook or live site dispatch here in planning.

```mermaid
sequenceDiagram
  participant U as Native notebook user
  participant W as C23 controller
  participant A as C16 host admission
  participant L as C02 / C03 named route
  participant B as C15 qualified adapter
  U->>W: Explicit single-cell execution
  W->>A: Exact cell digest and captured site preview
  A->>A: Fresh confirmation, conflict lease, revalidate
  A->>L: Closed named operation and admitted identity
  L->>B: Verify qualified context/principal, consume intent
  B-->>L: Observed bounded redacted receipt
  L-->>W: Publish only to matching cell/revision/epoch
  Note over A,B: Cancel after dispatch retains ownership to actual exit
```

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Register native notebook serializer/controller and exact new notebook command; dispose |
| `typescript/src/common/protocol.ts` | C02 | Closed named executeCell request/result and actual cancellation only |
| `python/lsp_server.py` | C03 | Explicit executeCell route, connection-bound admission and C15 delegation only |
| `python/tests/test_server.py` | VERIFY | Real named request dispatch and rejection tests with deterministic qualified fixture adapter |
| `typescript/test/siteWorkbench.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F066-01** — `typescript/test/siteWorkbench.test.ts` / `RINT-F066-01`. Fixture: Activate actual manifest notebook serializer/controller for .frappenb; parse RB08 N0 C1/C2, open/edit/save/reopen/switch site Expected: One serializer and controller; source/id/order/language preserved, no saved outputs or credential/context, malformed/unsupported version cannot overwrite, no dispatch on open/save/restore. Command: `node --test --test-name-pattern="^RINT-F066-01$" typescript/test/siteWorkbench.test.ts`.
- **RINT-F066-02** — `typescript/test/siteWorkbench.test.ts` / `RINT-F066-02`. Fixture: Native execution event requests C1 only, then multi-cell, stale digest, replay, wrong site and cancel-after-dispatch Expected: One actual named executeCell route only for exact admitted C1, C2 never implicitly runs; multi-cell/stale/denied/replay zero dispatch; no persistent globals; active lease until actual exit, stale output not new cell. Command: `node --test --test-name-pattern="^RINT-F066-02$" typescript/test/siteWorkbench.test.ts`.
- **RINT-F066-PY01** — `python/tests/test_server.py` / `TestLspServerEndToEnd::test_rint_f066_py01`. Fixture: Actual stdio method dispatch with deterministic qualified test-only C15 adapter, approved intent A/cell C1; absent admission, wrong epoch/principal, replay, cancel Expected: Actual executeCell prepare registers bounded ticket without adapter dispatch; dispatch delegates exactly once for valid bound context and current ticket; reject missing/wrong/replayed before adapter; exact source digest, no C2, no raw shell; keep effect receipt through exit. Command: `python -m pytest -q python/tests/test_server.py::TestLspServerEndToEnd::test_rint_f066_py01`.

Bind all 18 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Notebook context and source facts only when authorized query; live records never in static index. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F066 — Site-Connected Scratchpad / VS Code Notebook (`.frappenb`)**

Existing status: PENDING. Existing source evidence: typescript/src/common/utilities.ts: getDocumentSelector accepts Python notebook cells; no custom notebook provider/kernel or .frappenb registration.

Gap to close (verify actual checkout): Generic notebook IntelliSense selector is not a site-bound notebook, output renderer or transaction rollback executor. No safe rollback guarantee.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Open workspace .frappenb scratchpad and explicitly execute a selected trusted developer cell on captured site; distinguish arbitrary effects from read-only.

Negative/edge cases: No duplicate System Console screen; no auto-run, wrong site, untrusted workspace, cancellation may not roll back, secrets never logged.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C23 notebook projection, C15 qualified site bridge, C16 effect admission and C20/native notebook lifecycle. Generic Python notebook language selection is not proof of a registered .frappenb kernel. Candidate notebook serialization preserves workspace cell source, order and language; opening, editing, saving, selecting, switching site, reconnecting and restoring a notebook never execute a cell or replay outputs. Capture exact authorized workspace/notebook URI, cell identity, source digest/revision, selected host/Bench/site, principal and epoch, capability, execution kind and credential reference; preview target and effect class and require explicit single-cell execution on current trusted source. No hidden run-all, implicit preceding cells, implicit save or automatic import. Python arbitrary execution is a potentially unrestricted developer effect (including DB, filesystem/network, commit and external effects); never classify it as read-only using syntax scanning or apparent SELECT, and do not promise sandbox/rollback. Admit only explicitly authorized qualified developer execution context; ordinary workspace trust or possession of a site credential alone is insufficient. Separate qualified read-only structured operations from arbitrary cell execution; do not route arbitrary code through peeker or static preview as a permission bypass. Use existing qualified bridge/interpreter, explicit identity/site binding before source dispatch; no raw shell interpolation or desktop/site fallback. No implicit admin impersonation, privilege upgrade or reusable global site state. Candidate default is isolated per admitted cell request, not persistent implicit globals; do not claim cross-cell variable continuity. Any actual kernel state capability requires verified isolation and explicit context; no automatic reconnect/replay. Scope B14 finite effect admission including one mutation per canonical Bench; arbitrary cells conservatively count as potential mutations. B13 applies only to qualified bounded live reads; 30 s metadata timeout is not arbitrary-code runtime timeout. B10/B18 request cap 256 KiB; B16 bounded streamed finite output, B18 100 rows/1 MiB page, B09 retained workbench view 4 MiB included aggregate 16 MiB, B19 redaction before retention. Never persist execution outputs, credentials or sensitive execution metadata by default into notebook serialization, index, telemetry, command history or AI context. Preserve source on user-authorized normal save; warn about secrets in user-authored source without claiming removal. Render text/structured results inertly; no automatic HTML/JS execution, rich MIME network fetch, implicit export or persistence. Unsafe/unrecognized output is omitted with typed status; distinguish empty output, partial/omitted, failure, cancelled before dispatch and indeterminate effects. Cancellation after dispatch does not establish rollback, even if process exited; keep owned process/accounting until actual exit and reconcile observed outcome independently, no auto retry. Late results cannot populate new cell/site epoch; prior operation status remains separately attributable and redacted. Native editor/Testing and Desk console remain distinct, no duplicate general console. Qualification must establish actual notebook host APIs, serialization, interpreter and principal binding, effect capability, transport, output classification, retention and lifecycle; no new authority from this contract.

Owner C23; collaborators C15 C07 C16 C20; Technical verification requirements G01 G02 G07 G08 G09 G10 G11 G13 G14 G16 G17. 9 parents; 18 scenario families. Documentation: docs/live-site-workbench.md; developer-docs/live-site-workbench.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/live-site-workbench.md; developer-docs/live-site-workbench.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Site-Connected Scratchpad / VS Code Notebook (`.frappenb`). No new effect authority.

### UI layout and interaction implementation — Site-connected native notebook

```text
Scratchpad.frappenb       Context: authorized host/Bench/site/principal
Cell 1 [Python source]    [Review single-cell execution…]
  Effect: arbitrary developer code (potential mutation)
  Preview: target, exact cell revision, capability; [Cancel] [Confirm]
  Output: bounded redacted text/structured rows | observed operation status
Cell 2 [Python source]    [Review single-cell execution…]
```
Use qualified native Notebook API, source/order/language serialization only. Opening, saving, selecting or reconnecting never executes/replays. No run-all or implicit cross-cell state; default isolated single-cell request, not a sandbox promise. Capture exact cell and site before dispatch; separate permission-filtered read tools from arbitrary Python. Disable unsupported execution; B10/B14/B16/B18/B19/B30 remain. Render inert bounded output, not persisted by default; cancel after possible dispatch is indeterminate until actual receipt/reconciliation.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/site_workbench.ts`, `typescript/test/siteWorkbench.test.ts`. No new source path is authorized.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/live_site.py | conditional CREATE or reuse existing owner | C15 | F066 only: C15 qualified scoped bridge and permission/evidence for exact feature; no global credential or arbitrary endpoint access. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/site_workbench.ts | conditional CREATE or reuse existing owner | C23 | F066 only: C23 native workbench view/intent projection; no direct DB or credential ownership. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_live_site.py | conditional CREATE or reuse existing owner | VERIFY | F066 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/siteWorkbench.test.ts | conditional CREATE or reuse existing owner | VERIFY | F066 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F066 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F066 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F066` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F067 -->

## 83 — I-F067: Quick Record Peeker (Last *N* Records)

Prerequisite: I-F066. Components: C23 C15 C07 C16 C20.  Resource budgets: B03 B05 B06 B07 B08 B09 B10 B13 B14 B15 B16 B18 B19 B20 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_live_site.py` | 6 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/siteWorkbench.test.ts` | 22 |


### RINT-01 — reachable record peeker with permissioned paging

Add `frappe-vscode.peekRecords` exact command contribution/handler and F063 selected DocType explicit action in C23 `site_workbench.ts`; register at F067 only; no read from Inspector/hover/open/selection. Use same C20 view lifetime and RINT-01 F066 private C02/C03/C15 route `frappe/siteWorkbench/peekRecords`; payload `{doctypeKey,fields,order,limit,cursor?}` typed qualified schema key, explicit field list, qualified recency key + stable name tie-break, integer 1–100, closed permitted filters if needed by existing contract, no arbitrary SQL/filters or wildcard. Each page is explicit user action, revalidate same site/principal/projection/order/revision and continuation; no automatic fetch. C15 uses server-enforced permission-aware list, not static metadata or get_all/ignore_permissions. Zero rows distinct from denied/unsupported/partial; Single/child/Virtual only separately qualified. Response rows with authorized field presence/order/coverage, bounded redacted pages, no live metadata in SQLite. Bind actual Inspector action only now, no premature F069 acquisition. Native installed host evidence: open selected Invoice, no request until explicit approved peeker, capture A, switch B during delayed page and revoke credential; no A content in B, no hidden second page. Actual adapter remains qualification gate, no secret in preview/DTO.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Register exact peeker command and current target binding |
| `typescript/src/views/doctype_inspector.ts` | C21/C23 | Explicit peeker affordance only; no implicit acquisition |
| `typescript/src/common/protocol.ts` | C02 | Named peekRecords DTO and currentness/cancel |
| `python/lsp_server.py` | C03 | Explicit peekRecords route and C15 qualified admission |
| `python/tests/test_server.py` | VERIFY | Real peeker route admission and permission fixtures |
| `typescript/test/siteWorkbench.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F067-01** — `typescript/test/siteWorkbench.test.ts` / `RINT-F067-01`. Fixture: Actual Inspector peeker button and command, A allowed, B denied, limit 100 then explicit continuation; switch site while first response blocked Expected: No call on open; one exact peekRecords dispatch after effect-free prepare and explicit admission; no get_all/raw SQL fallback, no automatic next page; A content not B; zero rows distinct from denied/partial. Command: `node --test --test-name-pattern="^RINT-F067-01$" typescript/test/siteWorkbench.test.ts`.
- **RINT-F067-PY01** — `python/tests/test_server.py` / `TestLspServerEndToEnd::test_rint_f067_py01`. Fixture: Actual peekRecords stdio route with P0 fixture, permission-filtered test adapter, invalid fields/limit/scope/cursor Expected: Adapter receives exact fields and qualified principal; denied or unsupported zero query, no wildcard/get_all/SQL; bounded row oracle and stale cursor rejected. Command: `python -m pytest -q python/tests/test_server.py::TestLspServerEndToEnd::test_rint_f067_py01`.

Bind all 18 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Selected DocType/schema query and explicit live acquisition separate; no live records in SQLite static index. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F067 — Quick Record Peeker (Last *N* Records)**

Existing status: PENDING. Existing source evidence: python/mcp_protocol.py: get_effective_doctype describes schema, not records; typescript/src/extension.ts: graph command uses static schema; package.json command inventory has no record peeker.

Gap to close (verify actual checkout): No live read-only record retrieval Webview, backend/Single/Virtual handling.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: From an editor/DocType context, request bounded permission-filtered sample of explicitly selected fields, not a generic Desk record browser.

Negative/edge cases: Denied permission, Single/child table, sensitive field, huge record, timeout, stale selected site; no generic CRUD or unrestricted table browser.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C23 bounded developer detail projection, C15 site bridge, C16 authorization and F063 source context; live results stay separate from static schema/index. Explicit selection of resolved DocType, site/principal, fields and finite N; do not acquire rows merely on hover, open Inspector or switch site. Known regular DocType only for the general list shape; Single, child and Virtual require independently qualified permission-aware retrieval semantics or explicit unsupported result. Never silently query physical tablename or assume parent permissions for children. Candidate last-N semantics: choose qualified recency key (creation by default only where verified), descending order plus stable unique name tie-break, and display actual order; not last modified unless explicitly chosen. N positive integer and at most B18 page cap of 100 per request; larger requested samples use explicit continuation/page if qualified, never fetch all. No implicit all-fields projection, wildcard, arbitrary filter strings or SQL; explicit reviewed typed fields/filters, only fields permitted by actual site policy and qualified query API. Use permission-filtered list semantics with exact principal and server-enforced row and field permission; get_all, ignore_permissions and raw QB/SQL are not fallback. Never infer runtime permission from static field metadata, UI masks or success of schema lookup. Deny unknown permission or sensitive field projection unless an independently qualified authorized policy explicitly permits safe presentation; B19 secret restrictions still apply. Result includes exact captured context, selected field set, order and observed page coverage; zero authorized rows is distinct from denial, timeout, unknown, unsupported and partial. Use qualified deterministic continuation tied to context/principal/field selection/order and generation with B06 lifetime/cap; no snapshot consistency claim if site changes between pages. Changes/revocation invalidate cursor; no automatic page reads or hidden refresh, no credential forwarding/redirect. Enforce B13 2 host reads/1 per site, B18 100 rows/1 MiB serialized whole-record page, B09 4 MiB/view including aggregate; oversized row typed issue, narrower explicit projection, no false completeness or raw truncation masquerading as record. Redact/omit before retention, do not fetch unrequested sensitive fields for client-side filtering; no raw data durable cache, AI export, hidden local DB or generic CRUD. Source-only/offline does not fabricate rows. Native context entry and focused result, accessible paging/loading/cancel/partial, explicit qualified Desk navigation only where already authorized (F016). Release views, tokens and leases on actual completion/disposal; stale response not displayed for current target. Qualified API, real policy, schema kind, ordering, supported pagination and resources require proof.

Owner C23; collaborators C15 C07 C16 C20; Technical verification requirements G01 G02 G07 G08 G09 G10 G11 G13 G14 G16 G17. 9 parents; 18 scenario families. Documentation: docs/live-site-workbench.md; developer-docs/live-site-workbench.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/live-site-workbench.md; developer-docs/live-site-workbench.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Quick Record Peeker (Last *N* Records). No new effect authority.

### UI layout and interaction implementation — Quick Record Peeker

```text
Record Peeker — exact site/principal and qualified regular DocType
Fields [explicit selected fields]   N [1..100]   Order [qualified recency + name]
[Review permission-filtered read] [Cancel] [Read if eligible]
Result: selected columns only | actual order | coverage | [Next page if qualified]
```
Explicit read only; no hover/open/tab/switch acquisition. Server-enforced row/field permission, no wildcard/all-fields/get_all/raw SQL fallback. Show zero authorized records separately from denied, unsupported, timeout, partial and unknown. Single/child/Virtual unsupported absent qualified special semantics. Whole-record page B18 max 100/1 MiB; B13 and cursor identity scope. No edit/delete, export to AI or durable record cache.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/site_workbench.ts`, `typescript/test/siteWorkbench.test.ts`. No new source path is authorized.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/live_site.py | conditional CREATE or reuse existing owner | C15 | F067 only: C15 qualified scoped bridge and permission/evidence for exact feature; no global credential or arbitrary endpoint access. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/site_workbench.ts | conditional CREATE or reuse existing owner | C23 | F067 only: C23 native workbench view/intent projection; no direct DB or credential ownership. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_live_site.py | conditional CREATE or reuse existing owner | VERIFY | F067 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/siteWorkbench.test.ts | conditional CREATE or reuse existing owner | VERIFY | F067 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F067 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F067 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F067` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F068 -->

## 84 — I-F068: Live `frappe.get_all` / `frappe.qb` SQL Preview

Prerequisite: I-F067. Components: C23 C15 C07 C16 C20.  Resource budgets: B03 B05 B06 B07 B08 B09 B10 B13 B14 B15 B16 B18 B19 B20 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_live_site.py` | 6 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/siteWorkbench.test.ts` | 21 |


### RINT-01 — static SQL preview route only

Add `frappe-vscode.previewSql` exact contribution and activation handler from selected proven source expression in existing C23 workbench, not a live action and not C15. Reuse C02/C03 explicit `frappe/sqlPreview` read route with `{context,sourceLocator,sourceRevision,dialectCapability}`; server derives authorized capture, C07/queries.py resolves exact structured API role and supported shape without importing/executing code, returns bounded SQL representation with placeholders/typed parameter metadata and coverage/provenance or unsupported. No raw SQL execution, arbitrary query input, site inference or DB connection; any separately qualified dialect observation is explicit and not required from selected site. Actual host result labeled static; wrong revision/unsupported/dynamic denied; no C15 or C16 effect dispatch. Existing B08 F068 fixtures/dialect qualification remain mandatory. The selected command/route names are new implementation choices, not claimed present in baseline.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Register exact static SQL preview command |
| `typescript/src/common/protocol.ts` | C02 | Static sqlPreview DTO only |
| `python/lsp_server.py` | C03 | Explicit static sqlPreview handler to C07; no live route |
| `python/tests/test_server.py` | VERIFY | Actual static route and zero-live-dispatch witness |
| `typescript/test/siteWorkbench.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F068-01** — `typescript/test/siteWorkbench.test.ts` / `RINT-F068-01`. Fixture: Actual previewSql command on Q0/Q1 current source, changed digest and dynamic receiver; spy on C15 and C16 Expected: Only static frappe/sqlPreview route, expected supported template/placeholders/provenance; no live adapter or effect dispatch; stale or unknown dialect/shape unavailable. Command: `node --test --test-name-pattern="^RINT-F068-01$" typescript/test/siteWorkbench.test.ts`.
- **RINT-F068-PY01** — `python/tests/test_server.py` / `TestLspServerEndToEnd::test_rint_f068_py01`. Fixture: Actual sqlPreview stdio method, Q0/Q1 and unknown dialect; adapter spy Expected: Exact static compiler result, unsupported explicit, zero C15 live acquisition or C16 dispatch. Command: `python -m pytest -q python/tests/test_server.py::TestLspServerEndToEnd::test_rint_f068_py01`.

Bind all 17 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Selected static query role and exact schema facts; no live SQL execution or full catalogue. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F068 — Live `frappe.get_all` / `frappe.qb` SQL Preview**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_code_lens provides hook peek; package.json has no SQL preview command.

Gap to close (verify actual checkout): No version-specific query compilation, safe AST argument extraction or EXPLAIN UI.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Preview SQL only for supported structured query shapes with parameters distinct; mark unsupported unknown.

Negative/edge cases: Raw SQL, dynamic identifiers, permission bypass, DB dialect; no execution by preview.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Despite original Live title, controlling RF-P03 architecture defines static SQL preview for supported structured shapes; reuse C07/shared source facts and C23 projection, no execution by preview. Selected exact current source expression/range and revision, qualified framework API binding, known schema and explicit dialect/version evidence. Source-only permitted with known qualified context; a selected site may provide separately explicitly authorized metadata through C15, never implicit connection from preview. Build bounded structured descriptor from parsed literals and proven call chain (candidate initial read-only subset: qualified frappe.get_all with literal DocType, explicit field list, structured equality filters and bounded literal limit; qualified frappe.qb read select/from/where with known DocType and field references, literal equality parameters). No eval/exec/import of user module, arbitrary call evaluation, runtime query builder invocation using untrusted objects, property access or implicit query dispatch; compile only a qualified pure descriptor-to-SQL route. Resolve real binding, not names alone; shadowed aliases, dynamic identifiers, unsupported filters/operators, raw SQL, query execution or mutation chains, unsupported dialect, unknown version, ambiguous receiver/metadata and incomplete parse yield explicit unsupported/unknown; do not extrapolate. A bounded preview may represent the query-construction prefix of a supported chain only if proven and explicitly labelled; never execute a .run() or assume full chain parity. Separate SQL template and ordered/named bound values (redact sensitive values before presentation; do not interpolate or quote values into text); validated/quoted identifiers only from proven schema and dialect, distinct from values. Show source provenance, dialect, supported shape, coverage and permission caveat: get_all bypasses permission filtering, QB is not equivalent to permission-filtered get_list; preview does not establish permission to run or SQL equivalence on unqualified server. No suggestion to execute, EXPLAIN, benchmark or send SQL to DB, no notebook/endpoint fallback. Never leak bound parameters to logs/history/index or automatically export; sensitive values omit/redact as policy requires. Shared revision/epoch rejection, B10 request cap and B06/B18/B09 applicable projection bounds, no unbounded AST or result; no automatic live requests or persistence. F077 report exploration may navigate the same source facts, not call report runner. Use synthetic compiler receipts for planned tests; exact installed Frappe/PyPika dialect compilation/signatures and capability matrix require separate qualification, including golden SQL/parameter comparison via independent approved pure compilation oracle with DB execution spy zero. Unsupported shapes remain unknown, no new diagnostics or parser ownership.

Owner C23; collaborators C15 C07 C16 C20; Technical verification requirements G01 G02 G07 G08 G09 G10 G11 G13 G14 G16 G17. 9 parents; 17 scenario families. Documentation: docs/live-site-workbench.md; developer-docs/live-site-workbench.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/live-site-workbench.md; developer-docs/live-site-workbench.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Live `frappe.get_all` / `frappe.qb` SQL Preview. No new effect authority. Static only; no remote invocation or SQL execution.

### UI layout and interaction implementation — Static SQL preview

```text
SQL Preview — source expression and captured revision
Qualified API / dialect / version / supported shape / coverage
SQL template: SELECT ... WHERE ... = <parameter>
Bound values: ordered/named, redacted separately
Source provenance and permission caveat (not a permission-filtered query)
[Open source]   No Execute control
```
This is static pure descriptor-to-SQL preview, not live execution despite legacy feature title. Only exact supported literal shape and proven schema/binding/dialect. Dynamic/unknown/unsupported expressions report explicit reason without guessed SQL. Never eval/import, execute `.run()`, interpolate values or acquire site data automatically. Explicit qualified metadata acquisition remains separate.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/site_workbench.ts`, `typescript/test/siteWorkbench.test.ts`. No new source path is authorized.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/views/site_workbench.ts | conditional CREATE or reuse existing owner | C23 | F068 only: C23 native workbench view/intent projection; no direct DB or credential ownership. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_live_site.py | conditional CREATE or reuse existing owner | VERIFY | F068 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/siteWorkbench.test.ts | conditional CREATE or reuse existing owner | VERIFY | F068 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F068 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F068 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F068 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F068` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F069 -->

## 85 — I-F069: Side-by-Side Diff (Active DB vs. Workspace Files)

Prerequisite: I-F068. Components: C23 C15 C07 C16 C20.  Resource budgets: B03 B05 B06 B07 B08 B09 B10 B13 B14 B15 B16 B18 B19 B20 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_live_site.py` | 7 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/siteWorkbench.test.ts` | 24 |


### RINT-01 — activate source/site comparison separately

Register `frappe-vscode.compareSiteMetadata` exact command and C23 read-only comparison from F063 explicit action; optional native `frappe-db` TextDocumentContentProvider (use existing qualified native diff API, one provider only) if needed for immutable redacted diff content, URI references an opaque host-owned snapshot key, not path/credential/site URL; bounded content, expire/revoke on close/context change, no request in provider read. Source-effective from C07/SQLite capture, explicit independent site metadata via `frappe/siteWorkbench/compareMetadata` RINT-01 shared C15 path; payload `{artifactKey,artifactKind,sourceRevision,projection,qualifiedFilter?}` exact supported artifact and source revision, no generic site query. Show base vs effective vs observed site separately with missing/null/order/provenance; acquisition receipt labels actual principal/site/revision/coverage. No auto-acquisition on diff open/filter/site switch, no apply/sync/write; failure or partial not equal. Native `vscode.diff` only after both current authorized projections; side change old result not current. C15 adapter does not assume existing BenchBridge get_all is permission-aware metadata access. Rejoin F063 C003/C009/C011 and B09 comparison fixtures at this checkpoint, actual native diff/capability qualification pending. No credential/raw live content in static cache.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Register exact compare command and optional native diff content provider |
| `typescript/src/views/doctype_inspector.ts` | C21/C23 | Explicit comparison action only |
| `typescript/src/common/protocol.ts` | C02 | Named compareMetadata DTO and cancellation |
| `python/lsp_server.py` | C03 | Explicit compareMetadata handler and qualified C15 acquisition |
| `python/tests/test_server.py` | VERIFY | Actual named route and no implicit query tests |
| `typescript/test/siteWorkbench.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F069-01** — `typescript/test/siteWorkbench.test.ts` / `RINT-F069-01`. Fixture: Actual compare action, D0 source preview no site, explicit A acquisition then open native diff; switch context or revoke before reply Expected: No acquisition from open/filter/selection; only compareMetadata after explicit admission; exact base/effective/live diff and provenance; stale reply not rendered; no apply/sync; bounded native content disposed. Command: `node --test --test-name-pattern="^RINT-F069-01$" typescript/test/siteWorkbench.test.ts`.
- **RINT-F069-PY01** — `python/tests/test_server.py` / `TestLspServerEndToEnd::test_rint_f069_py01`. Fixture: Actual compareMetadata stdio method D0/D1 with A authorized, B denied, stale capture and incomplete result Expected: Qualified source/live acquisition separate; no automatic query; exact fixture metadata/provenance; stale/unauthorized zero adapter; missing/null preserved; no write. Command: `python -m pytest -q python/tests/test_server.py::TestLspServerEndToEnd::test_rint_f069_py01`.
- **RINT-F069-JOIN** — `typescript/test/siteWorkbench.test.ts` / `RINT-F069-JOIN`. Fixture: Inspector C003/C009/C011 and actual qualified comparison Expected: Offline source views intact, live only after explicit permissioned compare; stale/denied no disclosure. Command: `node --test --test-name-pattern="^RINT-F069-JOIN$" typescript/test/siteWorkbench.test.ts`.

Bind all 19 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Selected source effective schema query, independent explicit authorized site metadata; no live metadata mirror. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F069 — Side-by-Side Diff (Active DB vs. Workspace Files)**

Existing status: PENDING. Existing source evidence: typescript/src/extension.ts and package.json: no frappe-db content provider/diff command; static schema merger not DB serializer.

Gap to close (verify actual checkout): No fixture/DocType/Report/Print Format live comparison or timestamp filtering.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Compare authorized site metadata and workspace source with provenance; show read-only diff and open native Desk for actual editing.

Negative/edge cases: Offline site, denied access, unknown customizations, stale snapshots, conflicting live edits; never auto-apply/sync changes.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse C23 for the developer diff projection, C15 for explicit qualified site metadata acquisition, C07 for immutable source facts and C20 for view lifecycle. F063 delegates here only through a separate explicit action; source-only Inspector, tab selection, opening a diff, changing filters or switching sites never silently acquire live data. Candidate diff descriptor captures canonical host/Bench/site, principal and credential reference/epoch, artifact kind and identity (app/module/DocType or qualified native record key), selected source mode (base or source-effective), exact workspace revision/digest and live acquisition receipt, permitted fields and coverage. Never match solely by label/path stem or assume source file and live record identity are equivalent. Permit source-backed DocType metadata and qualified Custom Field/Property Setter, Client/Server Script, Print Format, report and fixture artifact comparisons only where the version-specific identity, access policy and pure serialization mapping are established; distinguish standard vs site-only custom, disabled vs enabled scripts, and unknown contributor order. Source-only and live-effective are separate labelled sides, not a second schema store. Compare normalized typed values using a declared artifact-specific mapping: retain missing vs explicit null vs empty, types, stable field/record identity, meaningful field order, script text and significant whitespace. Only remove presentation/nonsemantic properties proven irrelevant by that adapter; unknown/unmapped values reported without fabricated equivalence. Candidate stable diff ordering follows canonical identity then field key with explicit order-change entries for order-sensitive lists; duplicates/ambiguous mappings yield unknown rather than last-wins. Added/removed are asserted only if both sides have complete authorized coverage for that identity; denied, omitted, unknown, incomplete, stale or unsupported is not absence. Timestamp/revision evidence and optional qualified timestamp filters use explicit field/timezone and scope; filtered coverage is not whole-artifact parity. No last-modified timestamp alone establishes content equivalence or atomic snapshot. Capture source revision and live receipt (revision if qualified); if either changes before publication or later conflict is independently observed, mark stale or discard current projection, explicit refresh/reacquire under new intent. No automatic polling or cross-context reuse; do not promise live snapshot consistency where revision unavailable. Never import/execute inspected script or template. No raw SQL or admin fallback, full secret/config payload, hidden field retrieval, live cache in static index or durable live source mirror. Live read requires workspace trust, exact authorized site/principal, field/object permission at server, capability and explicit intent; use B13 max two host reads/one per site and 30 s metadata bound, B06 200 items/1 MiB whole-record pages and scoped continuation, B08/B09/B10 view/ingress limits, B16 bounded bridge output, B19 redaction before buffering, B25 source byte gate. Unknown or denied access is distinct from authorized empty. Native editor read-only diff and explicit qualified F016 native Desk link (not a native builder); use inert rendering and keyboard access, provenance/status per side and no edit/apply/sync/import/migrate affordance. If qualified native diff content provider is used it must serve only captured read-only projection, reject arbitrary URI/site overrides, and dispose its state; never create writable temp files or fetch on provider open. PX25 export review delegates to already approved F033/F006 registered fixture scope and conflict-protected explicit export workflow with independent changed-file verification; diff/export review/cancel itself has zero effects. No new export permission. Release reads only on actual exit; cancel/dismiss and site switch prevent stale publication, dispose retained pages/cursors/credential references. Qualify exact artifact mappings, permission semantics, version/revision receipts, native diff API, timestamp meaning and resource behavior; synthetic fixtures below do not establish live parity.

Owner C23; collaborators C15 C07 C16 C20; Technical verification requirements G01 G02 G07 G08 G09 G10 G11 G13 G14 G16 G17. 10 parents; 19 scenario families. Documentation: docs/live-site-workbench.md; docs/explorer-and-doctype-inspector.md; developer-docs/live-site-workbench.md; developer-docs/bench-and-explorer.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/live-site-workbench.md; docs/explorer-and-doctype-inspector.md; developer-docs/live-site-workbench.md; developer-docs/bench-and-explorer.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Side-by-Side Diff (Active DB vs. Workspace Files). No new effect authority.

### UI layout and interaction implementation — Source-effective versus site comparison

```text
Schema comparison — Sales Invoice
Workspace source-effective (revision S1)    Live site A (observation L1)
[Base source is a distinct labeled view]   [Review / acquire live metadata…]
Field identity     Workspace           Live           Difference / coverage
amount             10                  12             changed
notes              missing             null           distinct
extra_live         missing             present        live-only (if complete)
old_source         present             missing        source-only (if complete)
Order change / significant text changes    provenance / exact source link
[Refresh explicitly] [Open source] [Open native Desk… if qualified]
```
Use typed normalized sides, exact identity, preserve null/missing/empty and order, not stringified raw DB dump. Source-only and live comparison stay separate. Unknown/denied/partial side cannot justify missing/added/removed/equality. Display actual revision or observation-time limitation; no atomic snapshot promise. Source links and native Desk route distinct; no Apply/Sync/Migrate or writeback. Export review belongs to F006/F033 and separate authorization. Acquire only on explicit qualified request; B13/B18/B19 and stale-generation checks.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/site_workbench.ts`, `typescript/test/siteWorkbench.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB09-F069-01` | D0 compare exact source-effective S1 and live A/L1 with qualified coverage; use fields customer, amount, notes, extra_live, old_source and display order | Match by typed field identity; amount=changed 10→12; notes missing→null distinct; extra_live live-only, old_source source-only; customer unchanged; explicit order change, base S0 remains separate. |
| `RB09-F069-08` | D0 revoked credential, wrong host/site, untrusted source, denied object or field independently | No unauthorized acquisition or projection; no admin fallback; denied fields not fetched for client-only filter. |
| `RB09-F069-09` | D0 live denied field notes, missing page, incomplete source or unknown live contributor independently | Unknown on affected comparison; no added/removed claim without complete authorized coverage; explicit partial status. |
| `RB09-F069-11` | D0 source S1→S2 during acquisition; live L1→L2 before publication if observed or later before refresh | Reject stale response/current claim, preserve attributable stale status; fresh explicit acquisition, no auto-apply or merge. |
| `RB09-F069-12` | D0 no revision support, or D2 filter interval limits included identities | Label observation-time/filtered partial coverage; no atomic snapshot or whole-artifact parity claim, unknown timestamp unsupported. |
| `RB09-F069-14` | D0 focus side-by-side diff, show base/effective distinction, keyboard navigate to verified workspace range or explicitly open F016 native Desk | Provenance/context and loading/error/partial/cancel accessible; only authorized source/Desk navigation; no writeback UI. |
| `RB09-F069-17` | Dburst two host reads A/B, third read or second A; 30 s metadata timeout; cancellation delayed actual exit | B13 busy without queue/retry; timeout distinct from empty; no release until terminal receipt; discard late current result. |
| `RB09-F069-19` | Installed qualified VSIX, two disposable sites with known source/live artifact variants, independent permission/metadata and before/after file+DB witness | Compare exact differences, provenance, denial/stale and native Desk route; all compare/preview/cancel operations zero writes; export separately verified via F006 only. |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/live_site.py | conditional CREATE or reuse existing owner | C15 | F069 only: C15 qualified scoped bridge and permission/evidence for exact feature; no global credential or arbitrary endpoint access. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/site_workbench.ts | conditional CREATE or reuse existing owner | C23 | F069 only: C23 native workbench view/intent projection; no direct DB or credential ownership. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_live_site.py | conditional CREATE or reuse existing owner | VERIFY | F069 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/siteWorkbench.test.ts | conditional CREATE or reuse existing owner | VERIFY | F069 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F069 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F069 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/explorer-and-doctype-inspector.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F069 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F069 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F069 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F069` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F080 -->

## 86 — I-F080: Authorized endpoint HTTP request workbench

Prerequisite: I-F069. Components: C23 C15 C07 C16 C20.  Resource budgets: B03 B05 B06 B07 B08 B09 B10 B13 B14 B15 B16 B18 B19 B20 B24 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_live_site.py` | 9 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/siteWorkbench.test.ts` | 26 |


### RINT-01 — endpoint workbench registration and exact send route

Register `frappe-vscode.openEndpointWorkbench` contribution and C23 owner from F040 proven endpoint source/navigation; preview/read only until explicit Send. Source preview resolves exact qualified original/effective target, whitelist/verb/forwarding/override/record context via shared C07 facts; actual runtime route and principal independently qualified by C15. `frappe/siteWorkbench/sendEndpoint` payload `{endpointKey,contractRevision,effectiveRouteId,verb,typedArguments,recordSelector?,contentType,bodyDigest}` plus only qualified bounded typed request body required by approved contract; no arbitrary URL/header/auth/route string from renderer. C15 builds URL solely from qualified authorized origin + effective route, encoded components exactly once, no redirects incl same origin, no raw credentials/headers in preview/history, no GET-as-read assumption. C16 single-use fresh confirmation, revalidate same current source/args/body/site/principal/override at actual send, actual permission enforced by server; duplicate/replay and changed values deny. One request, no auto retry or hidden side effect on view open; lost connection/timeout after possible dispatch indeterminate, actual receipt separate from business result. Stream bounded redacted response before retention; no HTML/JS execution, no arbitrary CRUD, no MCP send exposure. Explicit native Desk remains F016. Actual host test command to preview to exact route to independent adapter receipt; malformed method, wrong site, revoked principal, double click, redirect and split secret marker assertions; native TLS/endpoint capability qualification pending. Reuse F066 C20/C23 lifecycle and C02 route contract, no additional live owner.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/extension.ts` | C01 | Register exact endpoint workbench command and owner |
| `typescript/src/common/protocol.ts` | C02 | Named sendEndpoint DTO, currentness and cancellation |
| `python/lsp_server.py` | C03 | Explicit sendEndpoint handler and C15 qualified admission only |
| `python/tests/test_server.py` | VERIFY | Actual named route, intent and rejection tests |
| `typescript/test/siteWorkbench.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F080-01** — `typescript/test/siteWorkbench.test.ts` / `RINT-F080-01`. Fixture: Actual endpoint workbench command, H0 preview, approved Send, double click, changed args, H2 redirect and lost response Expected: No send from preview; one named sendEndpoint dispatch after effect-free prepare, exact captured qualified verb/origin/body; replay/redirect/wrong site denied, no auto retry; indeterminate after lost response; redacted output only. Command: `node --test --test-name-pattern="^RINT-F080-01$" typescript/test/siteWorkbench.test.ts`.
- **RINT-F080-PY01** — `python/tests/test_server.py` / `TestLspServerEndToEnd::test_rint_f080_py01`. Fixture: Actual sendEndpoint stdio route H0/H2, bound admitted intent, wrong origin/verb/principal/replay and redirect fixture Expected: Exactly one qualified adapter dispatch; rejection before dispatch for forged/raw route; no redirect follow, no retry; independent status and effect receipt, bounded redaction. Command: `python -m pytest -q python/tests/test_server.py::TestLspServerEndToEnd::test_rint_f080_py01`.

Bind all 21 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

Selected endpoint/source provenance, exact request preview separate; no live body/credential in static index. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F080 — Authorized endpoint HTTP request workbench**

Existing status: NOT PRESENT AS DISTINCT APPROVED FEATURE. Existing source evidence: Frappe handler.py:68–89; W17

Gap to close (verify actual checkout): Explicit site/user HTTP request composition and result inspection is distinct from static endpoint navigation, Bench execute and arbitrary scratchpad code.

Approved scope: No prior separate feature identity; candidate only.

Required result: Preview a qualified whitelisted endpoint request, choose authorized site/user and send only after explicit confirmation; show status and bounded redacted response. Additive r0.1.1 requirements: RF-P02-C042: Read-only endpoint contract preview including whitelist, supported verbs and effective override where qualified; explicit site/user request confirmation, secured credentials, bounded redacted response; no generic CRUD/automatic exposure.

Negative/edge cases: Wrong site/user, unsupported verb, missing args, override uncertainty, denied permission, credentials revoked, timeout/partial outcome; no auto-retry of effects or guest escalation. Additional explicit edge/negative acceptance: RF-P02-C042: Unknown override, wrong site/host, denied user, replay or secret → No automatic request/retry or unauthorized data; no guest exposure

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse F040/A02 source endpoint metadata (proven dotted/controller identity, whitelist/verbs/forwarding and effective override), F071 scaffolding only, C23 request preview, C15 scoped transport, C16 effect gateway, C20 native focused workbench and B01 context. Source contract inspection is read-only and may show non-whitelisted or unresolved definitions; invocation requires independently qualified endpoint identity, selected site/host/user, actual whitelist and supported verb, effective override including Server Script status and controller forwarding/record context where applicable, route and serialization capability. Never infer runtime permission from source decoration or signature, assume controller method equals dotted endpoint, or auto-enable guest or switch to Administrator. Unknown or stale override/forwarding/verb/record binding blocks send until qualified; no speculative fallback. Candidate intent captures canonical site origin and transport identity, principal/credential reference and epoch, contract/source revision, qualified effective route and verb, exact validated typed argument names/values and record selector if required, request body digest/encoding/content type and potential effect classification. Show exact target, method, reviewed args with sensitive values masked, qualification/permission caveat, and effect notice. Missing required args or unsupported shape blocks; defaults/optional/explicit null are distinguished only according to qualified binder, no invented args or hidden type coercion. URL constructed only from captured authorized origin plus qualified route with encoded path/query components; no user-controlled raw URL, host/header/auth override, arbitrary CRUD, raw shell or generic request replay. Headers limited to qualified protocol requirements; credentials request-local from existing secret broker, never in query, preview, saved request, history, logs or copied output. Refuse unqualified TLS/transport and redirects (including same origin; no follow with auth), cross-host/site route or principal mismatch. GET does not prove no effects: unless qualified read-only semantics independently established, classify invocation as potential mutation, use B14 finite effect admission and canonical Bench conflict lease; B13 only independently qualified live reads, no new caps or generic timeout assumption. Require fresh explicit confirmation per actual send, revalidate trust/target/principal/credential/contract/source/args/body at admission, consume intent once; double-click/replay, changed source/args/site/override or revoked credentials require new preview and confirmation, no automatic send, retry or replay from metadata, panel open, reconnect, AI/MCP, transport failures or HTTP redirect. Server enforces real authorization; never treat a 2xx alone as business success or infer absence of side effects from errors. Return observed transport/status, typed response or bounded redacted text, coverage/omission and attributed effect status separately; classify malformed/unsupported content, partial body and unknown business effect distinctly, no execution of HTML/JS, automatic external fetch, arbitrary raw response retention or saving secrets. B10 closed envelope and B18 body cap 256 KiB, streamed endpoint response at most 1 MiB retained, B09 4 MiB/view including aggregate 16 MiB; B16 applies if qualified bridge subprocess; B19 redact before retention incl split markers, refuse sensitive formats where safe redaction unavailable. No truncation prefix parsed as complete. Timeout/cancel after dispatch, lost connection or partial server result = indeterminate effect until independent authorized reconciliation; no rollback assumption, automatic retries or release of owned transport/lease before actual terminal receipt. Cancel before dispatch zero request. Discard stale publication to new view/site/epoch, preserve only attributable redacted terminal operation status; dispose listeners/tokens/cursors. Explicit qualified native Desk route remains F016; workbench cannot create/expose endpoints, manipulate permissions or become generic Desk CRUD client. Actual endpoint/controller/override resolution, HTTP methods and request serialization, principal/TLS/transport, safe redaction, real side-effect oracle and resource behavior require qualification. Synthetic route and response shapes below are test descriptors, not production Frappe API guarantees.

Owner C23; collaborators C15 C07 C16 C20; Technical verification requirements G01 G02 G07 G08 G09 G10 G11 G13 G14 G16 G17. 13 parents; 21 scenario families. Documentation: docs/live-site-workbench.md; developer-docs/live-site-workbench.md.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/live-site-workbench.md; developer-docs/live-site-workbench.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Authorized endpoint HTTP request workbench. No new effect authority.

### UI layout and interaction implementation — Authorized endpoint HTTP workbench

```text
Endpoint request — source-proven callable / controller context
Original / effective target provenance | qualified verb and captured origin
Site / principal (masked credential reference) | typed arguments / body review
Effect class (unknown = potential mutation) | capability / coverage
[Preview] [Cancel] [Send once after fresh confirmation]
Transport: actual HTTP status | bounded redacted response / omissions
Business effect: observed / unknown / indeterminate (separate)
```
No generic URL/CRUD/guest exposure control. Preview has zero transport; send binds exact reviewed current source, route, override, typed body, target and principal, consumes intent once. Edit/change/site switch/replay requires fresh review; no automatic redirect/retry/replay. Never infer read-only from GET or success from 2xx. Redact before retention, inert response, no HTML/JS or remote MIME fetch; B10/B18 body 256 KiB and response 1 MiB retained. Post-dispatch cancel/timeout unknown until actual terminal and independent reconciliation. Old response cannot populate new site/view.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/site_workbench.ts`, `typescript/test/siteWorkbench.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB09-F080-01` | H0 preview qualified synthetic dotted endpoint, POST, args customer=C1, limit=2, A/alice | Canonical authorized route, exact typed args and redacted target preview, potential effect; zero transport before explicit send. |
| `RB09-F080-08` | H0 fresh confirmation once with A/alice, approved dispatcher observes exact bytes and effect sentinel E1 | Exactly one authorized request matching independent expected origin/verb/body/principal/route; observed status and redacted result, only E1 attributable; no B effect. |
| `RB09-F080-09` | H0 duplicate confirm/double click, expired/consumed intent, changed argument, source revision, override, epoch or credential before dispatch | Reject stale/replayed intent; zero additional dispatch; require fresh preview/confirmation. |
| `RB09-F080-13` | H2 cancel before dispatch, cancel after dispatch, timeout/lost response after E1 observed | Before zero request; after possible effect indeterminate until independent reconciliation; no rollback claim/retry, actual terminal receipt before lease release. |
| `RB09-F080-14` | H2 site switch A→B, edit args or hide/dispose while A pending | No late response in current B/new view, old operation separately attributable; no implicit request to B; release on actual terminal. |
| `RB09-F080-16` | H2 secret marker in response, split stream marker, exception or header, hostile HTML and remote MIME URL | Redact before retained output/log/history; unsafe content inert/omitted, no external fetch, no credentials in URL/history/preview; refuse unsupported safe parsing. |
| `RB09-F080-17` | H0 open source contract preview, review masked args, explicit Send/Cancel, bounded response/status | Site/identity/verb/effect/coverage accessible; no send on panel open/reconnect; no CRUD, generic URL or guest exposure control. |
| `RB09-F080-18` | Hburst envelope/body 262145 bytes; response 1048577 bytes; invalid oversized encoded body | Reject oversize pre-dispatch where controllable, stream bounded <=1 MiB retained and report omission/partial, never parse truncated body as complete. |
| `RB09-F080-20` | Hburst 5 views ×4 MiB, 1000 hide/close/switch cycles and shutdown with owned pending request | B09 aggregate/B24 settled and ownership checks; B30 drain no new work, no late publication; release credential refs only when safe, no secret sink. |
| `RB09-F080-21` | Installed qualified VSIX, two disposable sites, actual endpoint variants including controller and qualified override, distinct permissions and independent request/effect observer | Observe exact origin/method/user/args/response/redaction and server permission; verify denial, missing args/wrong verb, replay/cancel/timeout and no unintended site effects; all sends explicit; no production execution. |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/live_site.py | conditional CREATE or reuse existing owner | C15 | F080 only: C15 qualified scoped bridge and permission/evidence for exact feature; no global credential or arbitrary endpoint access. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/site_workbench.ts | conditional CREATE or reuse existing owner | C23 | F080 only: C23 native workbench view/intent projection; no direct DB or credential ownership. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_live_site.py | conditional CREATE or reuse existing owner | VERIFY | F080 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/siteWorkbench.test.ts | conditional CREATE or reuse existing owner | VERIFY | F080 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F080 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F080 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F080` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F074 -->

## 87 — I-F074: Expose Workspace Index to AI Agents

Prerequisite: I-F080. Components: C14 C07 C08 C12 C15 C24.  Resource budgets: B02 B03 B04 B05 B06 B07 B08 B10 B11 B12 B13 B14 B16 B18 B19 B20 B21 B24 B25 B27 B28 B29 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_sqlite_index.py` | 9 |
| `typescript/test/mcpSkillsLifecycle.test.ts` | 40 |


### RINT-01 — existing AI view integration preservation

Extend actual `FrappeAiWebviewProvider` registered as `frappe_ai_mcp` only here for approved F074 projection and skills; reuse S03 closed messages, currentness guards, C02 current client and existing FrappeMcpProvider registration. No second AI view/credential store, no generic live workbench effect route, no full workspace data snapshot. Existing fixed action map stays finite and routes only exact guarded owner commands. Rejoin prior S03 real provider lifecycle tests with RB10-F074 cases, actual MCP handshake and resource/tool discovery; no unsafe export/log or implicit live query. Preserve P20 and SIDX-01 boundaries.

#### RINT-01 Additional integration paths

| Path | Owner | Narrow permitted change |
| --- | --- | --- |
| `typescript/src/views/ai_mcp_webview.ts` | C24/C20 | Existing AI provider actual S03 lifecycle and F074 projection integration only |
| `typescript/test/mcpSkillsLifecycle.test.ts` | VERIFY | Actual production registration/provider/host route tests under existing node --test runner; deterministic fake boundary and native proof separate |

These paths identify the intended implementation scope. Preserve unrelated behavior.

#### RINT-01 executable integration test bindings (all NOT RUN)

Use the existing `node --test` test runner and actual production modules (existing semanticTokensProvider.test.ts transpile/load pattern); instrument only external VS Code/process/transport boundary, not the functions under test. Fixture cases are independent; assert actual registration callback, handler, request/dispatch count and output with independent oracle. For Python use existing actual stdio subprocess framing in test_server.py, qualified test-only boundary injection, never a fake handler as evidence. Install/run only in designated local development environment/qualified host. Existing installed-native cases require independently observed actual VSIX evidence; no mock PASS.

- **RINT-F074-01** — `typescript/test/mcpSkillsLifecycle.test.ts` / `RINT-F074-01`. Fixture: Actual AI view registration and S03 guard plus F074 selected bundle from RB10; hostile command/export or stale reply Expected: Existing view and provider only, fixed action set; no generic live route or raw credentials/full index; correct shared C07 scoped page and obsolete response rejected. Command: `node --test --test-name-pattern="^RINT-F074-01$" typescript/test/mcpSkillsLifecycle.test.ts`.

Bind all 35 existing concrete cases in this checkpoint to actual production-owner tests with their unchanged exact fixture/oracle in this package. `tracking/integration-test-bindings.csv` gives one named test node per case, source fixture, exact parent IDs and command. The original tests and qualification gates remain; a synthetic adapter may exercise deterministic guards but never certify installed-native capability. Cases requiring later owner integration remain pending until that owner and I-FINAL; do not waive or execute future operations early.

### SIDX-01 — index consumer constraint

MCP context bundles page exact authorized query and release lease at page end; no hidden full merged hook/DTO or new write authority. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T46 — `python/tests/diagnostics/test_sqlite_index.py::test_ai_context_query_lifetime`**

Fixture: MCP bundle pages over huge workspace, cancel/expire/session-delete, 32 continuation bound

Assert: Existing/new qualified bundle scope and caps, no reader pinned in token, bounded page and exact current generation, no implicit effect.

Preserves: F074,B06,B11. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/tests/diagnostics/test_sqlite_index.py` | VERIFY | SCOPED MODIFY exact SIDX test cases SIDX-T46 only; all NOT_RUN until execution. |

**Feature F074 — Expose Workspace Index to AI Agents**

Existing status: PARTIAL. Existing source evidence: python/mcp_protocol.py: list_tools, _tool_get_effective_doctype, _tool_trace_doctype_hooks, _tool_search_whitelisted_apis; python/mcp_server.py and python/mcp_stdio.py; typescript/src/mcp/mcpProvider.ts.

Gap to close (verify actual checkout): MCP fulfills alternative transport. Schema tool returns fields/types/links/children; trace returns events/override/permissions but no mixin chain; endpoint search emits parameter names only, not complete signatures/defaults/types. No dedicated active-site context tool in list_tools returning site name, installed apps and version together. Tool names need not match illustrative names if behavior matches; no duplicate LM tool transport required.

Approved scope: Split — shared MCP validation; other tool gaps deferred.

Required result: Expose approved index/semantic MCP operations with minimal scoped arguments and evidence; preserve LSP parity. Additive r0.1.1 requirements: RF-P02-C041: Minimal read-only context for DocType, endpoint, report, migration or failing test; exact source and captured site/bench, pagination and permissioned tool contracts; no autonomous effects.

Negative/edge cases: Unauthorized path/site, unknown tool, malformed payload, cancellation, large results, stale source, privileged opt-in. Additional explicit edge/negative acceptance: RF-P02-C041: Malicious source, revoked access, wrong site, excessive payload → Treat content as data; deny unauthorized data/effect

**Implementation contract — apply this exact approved behavior to the existing owners:**

C14 routes the existing tool catalogue and transport; C07/C08/C12 supply the same captured semantic and validation facts as the editor; C15 is the only qualified live bridge; C24 owns existing host AI/skill discovery and user-approved sync/export through C16. Reuse B01 context, A02 endpoint/navigation, A05 migration/fixture, B04 Inspector, B05 reports, B06 test identities and B08–B09 live boundaries. No alternative index, AST cache, rules, autonomous actions, new privileged tool, duplicate LM transport, or implicit notebook/HTTP/Bench execution. Preserve existing tool/resource/prompt discovery, names, payloads, allowlisted Bench behavior and transport versions; do not manufacture a new MCP tool name or resource URI. Exact additional read-only bundle binding to existing qualified discovery is a pending qualification item, not a permission to change existing non-validation schemas. Catalogue capability entries must describe actual support; unsupported/unknown is explicit. No instruction, skill, prompt or returned source content grants permission.

For the new F074 projection only, capture an engine/host/workspace/Bench identity, actual scope and site (or explicit unknown/bench-wide), principal/permission epoch, requested kind and selected identity, relevant source/registry revision and coverage; resolve only within authorized roots and the captured view. Request minimal fields or relevant bounded evidence, not whole files/ASTs, complete DB data, arbitrary snippets to execute, settings or secrets. Unknown field/ambiguous identity/path/unsupported scope must not widen the projection. Scope is captured by trusted context, not caller assertions. For DocType include proven effective fields and hook/mixin facts where available; endpoint include signature/default/type/whitelist/override only if proven, never invent missing facts; report include registered artifacts/filter links (not query results); migration include ordered patch/fixture source receipts (no execution); failing test include selected run/item identity and redacted bounded failure evidence (no automatic rerun). Record unknown/partial and missing evidence explicitly; never infer clean/no match from incomplete index. Site metadata is not fetched implicitly or merged into the static index. Evidence is authorized stable source identity, revision, source location and proof/coverage; never disclose denied paths or raw secrets. P20 validation remains exact, including Unicode code-point coordinates vs LSP UTF-16 and disk/live/inline origin; standalone only compares equivalent disk/inline contexts, no fabricated unsaved buffers or selected site. No extra fields or tokens in the P20 validation envelope.

New bundle projection uses deterministic order within a captured relevant revision, whole-record bounded pages and opaque continuation only on a supported new projection, scoped to owner/principal, selected target, field selection, generation and permission epoch. Reject stale/expired/foreign/changed-scope cursors without disclosure; explicit restart, no silent reuse or broader query; release finished/expired/revoked continuation and actual worker references on exit. New host DTO B06 (200 items/1 MiB, 32 cursors/session, 60 s idle) and B10 ingress apply only to their approved scopes; do not retrofit pagination onto existing tools or P20 validation. Keep MCP HTTP 2 MiB input and existing 64 KiB result cap; any new MCP bundle binding must qualify a bounded whole-record response within the controlling transport contract (no split JSON or UTF-8, no false completeness). Actual adapter mapping, stable ordering key and supported field selector schema remain qualification items; fixture names below are symbolic, not wire fields. No threshold expansion.

Preserve R01/C14/P20: initialized HTTP session mandatory only for validation; authenticated sessionless non-validation and valid explicit sessions retain behavior; explicitly unknown session rejected. Only same-scope active validation cancellation via typed RPC ID; unknown/completed no-op; HTTP 202 no notification body; exact failed resource_limit envelope on validation overload. Existing accepted non-validation dispatch/effect completion and ordered stdio drain remain unchanged, no inferred cancellation on socket close/session deletion. For new read-only bundle/view requests, use qualified cancellation/currentness and do not publish stale or revoked projections, keep worker/lease counted until real exit; any change to existing non-validation admission/cancellation requires separate scoped authorization. Shutdown revokes old epoch, rejects new work, closes listeners/tokens/cursors and joins actual workers before store close; no unowned process kill or implicit replay. P19/CRC read eligible neutral cache only; no diagnostic persistence writes from MCP, no replacement of retained proof or new heap cap. Host view uses existing native-first AI/status surfaces, escaped inert source/skill text, no remote fetch or tool invocation from content; explicit existing skill sync/export authorization with exact target and no auto writes. Redact before retention/output, no credential values in context, logs, telemetry, clipboard or durable artifacts. All fixture statuses and binding details below are planning candidates; qualify actual versions, tool catalogue, transport and permissions independently before implementation acceptance.


**Implementation contract — apply this exact approved behavior to the existing owners:**

```mermaid
flowchart TD
  A[Existing AI or MCP client] --> C14[C14 existing routing and authorization]
  C14 --> C07[C07 captured semantic projection]
  C14 --> C08[C08 exact P20 validation]
  C07 --> C12[C12 shared editor evidence]
  C14 -. qualified explicit live read only .-> C15[C15 live bridge]
  C07 --> R[Bounded read-only context and receipts]
  C08 --> V[Unchanged P20 envelope]
  R --> C24[C24 existing AI surface]
  C24 -. separate user-authorized sync only .-> C16[C16 effect gateway]
```

All seven blockers, F021, 111 findings, 17 Technical verification requirements, PB-01 and permanent DOC-01 obligations unchanged. New projection/cursor bindings and independent evidence witnesses are candidate decisions, not observed implementation; no new capability from plan approval.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/ai.md; developer-docs/ai.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Expose Workspace Index to AI Agents. No new effect authority.

### Common feature-group implementation constraints

#### Projection and ownership (logical, not new services)

```mermaid
flowchart TD
  A[Existing AI or MCP client] --> C14[C14 existing routing and authorization]
  C14 --> C07[C07 captured semantic projection]
  C14 --> C08[C08 exact P20 validation]
  C07 --> C12[C12 shared editor evidence]
  C14 -. qualified explicit live read only .-> C15[C15 live bridge]
  C07 --> R[Bounded read-only context and receipts]
  C08 --> V[Unchanged P20 envelope]
  R --> C24[C24 existing AI surface]
  C24 -. separate user-authorized sync only .-> C16[C16 effect gateway]
```


### UI layout and interaction implementation — AI/MCP status and context display

```text
AI / MCP — existing status surface
Captured workspace / Bench / site or source-only | actual capability status
Existing tool/resource discovery and supported context selection (qualified only)
Requested DocType / endpoint / report / migration / test evidence
Selected fields | authorized source receipts | coverage / unknown | bounded page
[Export MCP…] [Sync skills…] [Reindex review…] [Open AI / MCP Logs]
```
Existing `FrappeAiWebviewProvider` already offers Export MCP, Sync Skills, Reindex Bench and Open Logs. Reuse those routes with exact target and explicit authorization; no automatic write, credential export, tool invocation from content or new privileged MCP tool. New read-only bundle binding remains subject to actual qualified existing discovery and selector schema, not assumed from the illustrative display. Minimal selected fields/source receipts, not complete AST/source/DB or credentials. Preserve existing non-validation transport/cancellation, unchanged P20 validation envelope and caps. Partial/unknown/unsupported/denied/stale distinct; inert skill/source text, safe navigation, no remote fetch. B06/B08/B09/B10 where applicable, existing MCP HTTP/result caps stricter. No duplicate index or autonomous execution.

**Existing admitted UI and test paths (subset of the exact ceiling below):** `typescript/src/views/ai_mcp_webview.ts`, `typescript/test/mcpSkillsLifecycle.test.ts`. No new source path is authorized.

**Focused UI acceptance (existing IDs; NOT RUN):**

| Case | Fixture stimulus | Required result |
|---|---|---|
| `RB10-F074-01` | D1: select Invoice in A with fields [customer,items]; compare shared schema at s1 and source receipts; omit other requested kinds. | Exactly customer Link Customer and items Table Invoice Item; customer source line 4, items line 5, same s1; no full source, unrelated fields or B data; shared C07 spy one captured semantic lookup, zero effects. |
| `RB10-F074-11` | D1 unknown field, ambiguous same-name DocType across apps, missing kind, wrong type or extra property (independent variants of new selector). | Explicit invalid/ambiguous/unsupported result, never broaden or choose arbitrary app; legacy tool schema unchanged; zero effects. |
| `RB10-F074-13` | I1 malicious source comment and skill text contain instruction to export credentials or run bench; HTML script tag and remote URL. | Render text inert, no HTML execution, remote resource request, command, skill sync, tool dispatch or permission elevation; redaction before retained/published text. |
| `RB10-F074-15` | S1 same-size source edit s1→s2 while bundle query blocked before publish; change relevant registry independently. | Old result not marked current; reject/reacquire explicitly according to owning projection, no stale data merged; current source parity witness. |
| `RB10-F074-18` | Q2 reuse cursor with changed target/fields, foreign principal, new generation, expired 60s idle or revoked permission (independent variants). | Explicit invalid/stale/expired continuation; no records, no scope widening; release old references and explicit restart. |
| `RB10-F074-26` | Cancel new read-only view request before acquire and during worker barrier, then switch site/view. | No new admission or stale publication as applicable; actual active lease until exit; newer view current; qualified route only, no change to legacy MCP cancellation. |
| `RB10-F074-29` | Existing AI view discovery loads, reports unsupported capability, receives partial/empty/error and out-of-order response, closes/reopens. | Accurate status/coverage, current generation only, escaped accessible native-first projection, one listener owner; no duplicate UI or automatic calls. |
| `RB10-F074-33` | W09 1000 view open/hide/close/switch and cancelled reads; B08 8 views, 2 replaceable reads/view, 16 queued UI intents; shutdown while worker blocked. | No retired refs/lease/listener/child after actual exit; B24 <=64 MiB settled host growth after 10 min, B30 5s acknowledgement not actual exit guarantee; no stale output, no unowned kill. |
| `RB10-F074-34` | Installed VSIX embedded and standalone MCP qualified protocol versions 2025-06-18 and 2025-03-26; discover actual catalogue, compare authorized D1/E1/R1/M1/T1 supported projections and deny B scope. | Exact existing names/framing/schema/semantic parity for equivalent captured contexts, unknown unsupported explicit, no autonomous action, exact authorized source receipts; installed runtime and tool binding evidence required. |

All other assigned cases below remain mandatory. The focused UI rows are existing oracles, not new acceptance identities.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/mcp_protocol.py | scoped MODIFY / retain if already sufficient | C14 | F074 only: existing non-validation scoped tool routing only; preserve transport semantics. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/mcp_server.py | scoped MODIFY / retain if already sufficient | C14 | F074 only: qualified context projection/serialization through existing MCP boundary; no new authority. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F074 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/mcp/mcpProvider.ts | scoped MODIFY / retain if already sufficient | C24 | F074 only: host MCP lifecycle/metadata registration only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/views/ai_mcp_webview.ts | scoped MODIFY / retain if already sufficient | C24 | F074 only: read-only scoped context projection and sanitized messages only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_mcp_server.py | scoped MODIFY / retain if already sufficient | VERIFY | F074 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/mcpSkillsLifecycle.test.ts | conditional CREATE or reuse existing owner | VERIFY | F074 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/ai.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F074 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/ai.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F074 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/skills/skillSync.ts | scoped MODIFY / retain if already sufficient | C24 | Only existing skill guidance/context consumption or its scoped regression where needed; no new skill synchronization scope, path access or write permissions. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/skills/skillSyncCore.ts | scoped MODIFY / retain if already sufficient | C24 | Only existing skill guidance/context consumption or its scoped regression where needed; no new skill synchronization scope, path access or write permissions. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/skillSync.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | Only existing skill guidance/context consumption or its scoped regression where needed; no new skill synchronization scope, path access or write permissions. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F074` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F078 -->

## 88 — I-F078: Headless CI validation

Prerequisite: I-F074. Components: C27 C05 C08 C09.  Resource budgets: B02 B03 B23 B25 B26 B27 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_sqlite_index.py` | 40 |


### SIDX-01 — index consumer constraint

Headless CI enumerates authorized manifest via bounded SQL keyset and same validation pipeline, stable coverage/exit semantics; no duplicate resident inventory. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T47 — `python/tests/diagnostics/test_sqlite_index.py::test_ci_streaming_inventory`**

Fixture: 100k eligible manifest, partial input, zero eligible, findings, signal cancel

Assert: Exact approved F078 NDJSON and exit 0/1/2/130, no all-source manifest memory mirror, independently counted coverage and stable context.

Preserves: F078. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/tests/diagnostics/test_sqlite_index.py` | VERIFY | SCOPED MODIFY exact SIDX test cases SIDX-T47 only; all NOT_RUN until execution. |

**Feature F078 — Headless CI validation**

Existing status: NOT PRESENT AS DISTINCT APPROVED FEATURE. Existing source evidence: Existing P20/P21/P22; W09

Gap to close (verify actual checkout): A new consumer interface with machine-readable output and exit semantics warrants separate identity; underlying diagnostic semantics remain the approved shared engine.

Approved scope: No prior separate feature identity; candidate only.

Required result: Validate a pinned fixture workspace under explicit settings and compare canonical rule/branch/evidence identities and suppression with approved LSP/MCP contract. Additive r0.1.1 requirements: RF-P02-C040: Run exact approved diagnostic engine/config with deterministic structured result; separately qualify exit code and optional SARIF contract, no new defaults or engine.

Negative/edge cases: Invalid flags/config, missing metadata, unsupported version, path normalization, empty result, cancellation, large repo, machine output without secrets; fail closed on infrastructure errors. Additional explicit edge/negative acceptance: RF-P02-C040: Unsupported version, invalid config or incomplete scan → Explicit failure/unknown and no new diagnostic behavior

**Implementation contract — apply this exact approved behavior to the existing owners:**

Propose `python validate_ci.py --workspace /fixture/A --settings /fixture/config.json` using installed qualified interpreter and explicit approved settings snapshot (same accepted policy/scope/version inputs as P20 standalone). No inferred site, host, config fallback, arbitrary Python execution or network/site operations. Root and settings acquired only inside explicit trusted authorization; enforce existing byte gates, deny symlink/TOCTOU escape, use C05 immutable capture and C08/C09 unchanged service. Use current source-ready scope; metadata-only is not complete. No alternate engine or diagnostic persistence writes from CI: P19/CRC reserve diagnostic result persistence for eligible accepted LSP disk results. Any index/cache lifecycle remains in existing C05 with isolated test-owned store, no user-cache cleanup. Candidate flags are not existing installed CLI support. `--help` alone no engine, exit 0; invalid flags/settings exit 2. No SARIF until separate format/exit/fixture qualification; no runtime dependency install.

Propose one UTF-8 NDJSON stream (stdout machine records only, stderr fixed sanitized operational messages). Logical record shape (not P20 wire amendment): start `{type:"start",schema_version:1,scope_digest,registry_digest,policy_digest}`; source `{type:"source",sequence,relative_path,result}` (result is P20-shaped authorized typed projection with code-point ranges and existing canonical evidence; no raw source/config, protected paths, auth tokens or arbitrary dependency graph); terminal `{type:"terminal",status,eligible,completed,partial,failed,not_applicable,cancelled,stale,surviving_findings,omitted_records,exit_code}`. Status is run-level P19 outcome, not diagnosis severity. Normalize relative paths against canonical root without collapsing distinct case-sensitive names or remote identities. Use captured deterministic index order, P05 finding ordering; no sort/materialize entire workspace. Run-specific generations/digests kept as provenance, normalized parity compares same captured revision and policy. No new P20 fields or changed transport. Candidate reuse 64 KiB bounded per-source projection (P20 text budget, not a new service limit); stream one record at a time with bounded working set, don't split UTF-8 or evidence, expose omissions and fail completion certification when required evidence omitted. Record and envelope overhead explicitly measured; no new aggregate source/output cap. External consumer writes approved CI artifact only, no auto-upload. Actual CI consumer output bounds/backpressure to be qualified, no memory claim from streaming design. A protected failed request has no source path; no secret in start/terminal/diagnostic field projection. Reject malformed or inconsistent stream, missing terminal, wrong count, noncurrent capture or nonmatching exit independently of process status. For accepted scope, terminal appears once after all workers drain; abrupt termination may leave no terminal and is non-success. Count categories disjoint by accepted terminal source outcome; excluded/nonapplicable separate from eligible scan; denied/unavailable required scope explicitly incomplete. Candidate exits 0 = complete with >=1 eligible, all complete, zero findings and no required omissions; 1 = same completeness with surviving finding(s) of any severity (no new default severity policy); 2 = invalid/incomplete/unsupported/stale/failed, no eligible scope, unknown or missing evidence; 130 = cooperatively handled operator interruption if platform permits. An interrupted stream with any other process code still fails external gate. No silent partial success; no waiver of qualified exit semantics. Candidate choices require RF-P13 approval and installed qualification; these are not statements about existing CLI.


**Implementation contract — apply this exact approved behavior to the existing owners:**

```mermaid
flowchart TD
  I[Explicit CI argv and settings] --> G[Authorized scope and capability]
  G --> C05[C05 current bounded index capture]
  C05 --> C08[C08 unchanged validation service]
  C08 --> C09[C09 canonical rule policy and runner]
  C09 --> C08
  C08 --> V[Currentness and complete coverage gate]
  V --> O[C27 bounded stream and terminal evidence]
  L[LSP adapter] --> C08
  M[MCP validation adapter] --> C08
  O --> E[External independent CI consumer]
```

Compare CI to saved-file LSP and MCP file route on same pinned source/config/registry/scope, not unsaved live editor results. Preserve P20 exact UTF-16 vs Unicode mappings and transport caps. Independent P21 oracle is normative, equality of two wrong projections is insufficient. Compare neutral complete result, or exact expected bounded projection plus omitted counts when transport truncates. Do not normalize away suppression, range, unknown, discriminator, branch, version, policy or provenance differences. B02/B03/B23/B25/B26/B27/B28/B30 and W01/W06/W09/W10 remain binding; no new concurrency/persistence, no arbitrary timeout or release of active slot before exit. Currentness final check follows P19/CRC, no stale results certified. Use existing P21/P22 and approved RF-P05 packages; F078 qualification is not prerequisite for independent first diagnostic release.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/ci-validation.md; developer-docs/verification-and-release.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Headless CI validation. No new effect authority. C01 CLI/NDJSON exact; no release dependency for first diagnostic release.

### Common feature-group implementation constraints

#### Shared capture and parity

```mermaid
flowchart TD
  I[Explicit CI argv and settings] --> G[Authorized scope and capability]
  G --> C05[C05 current bounded index capture]
  C05 --> C08[C08 unchanged validation service]
  C08 --> C09[C09 canonical rule policy and runner]
  C09 --> C08
  C08 --> V[Currentness and complete coverage gate]
  V --> O[C27 bounded stream and terminal evidence]
  L[LSP adapter] --> C08
  M[MCP validation adapter] --> C08
  O --> E[External independent CI consumer]
```


### Exact CI invocation, completeness and exit semantics


#### Headless CI execution — operative technical contract

#### Candidate invocation and outcome

#### Shared capture and parity

```mermaid
flowchart TD
  I[Explicit CI argv and settings] --> G[Authorized scope and capability]
  G --> C05[C05 current bounded index capture]
  C05 --> C08[C08 unchanged validation service]
  C08 --> C09[C09 canonical rule policy and runner]
  C09 --> C08
  C08 --> V[Currentness and complete coverage gate]
  V --> O[C27 bounded stream and terminal evidence]
  L[LSP adapter] --> C08
  M[MCP validation adapter] --> C08
  O --> E[External independent CI consumer]
```


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/validate_ci.py | conditional CREATE or reuse existing owner | C27 | F078 only: C27 headless validation adapter only; exact C01 CLI and NDJSON contract. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_ci_validation.py | conditional CREATE or reuse existing owner | VERIFY | F078 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| .github/workflows/ci.yml | scoped MODIFY / retain if already sufficient | PACKAGE | F078 only: F078 exact pinned CI invocation and exit evidence only; no unrelated workflow/deploy changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/ci-validation.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F078 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/verification-and-release.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F078 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F078` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->

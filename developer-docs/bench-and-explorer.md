# Bench, Explorer and Inspector internals

Bench and Explorer own site and process presentation, using the host session manager, protocol client, shared index and effect gateway. CodeLens uses editor projections; effective execution chains use shared semantic facts; Inspector and graph share one projection; report and translation catalogue owns report source; live metadata comparison belongs to the workbench.

[Developer documentation](README.md) · [Bench user guide](../docs/bench-and-sites.md) · [Explorer user guide](../docs/explorer-and-doctype-inspector.md)

The extension host owns site selection, Bench commands and Explorer presentation. The semantic engine supplies source facts and the shared Inspector projection. Every command captures an authorized host, Bench and site context; executing a command requires explicit effect admission, and a successful process exit must be reconciled with the observed outcome.

## How requests reach their owners

```mermaid
flowchart TD
    UI[Native site and Bench projections] --> Bench_and_explorer_UI[Bench and explorer UI Bench and Explorer]
    Bench_and_explorer_UI --> Host_session_manager[Host session manager captured context]
    Bench_and_explorer_UI --> Engine_and_index_storage[Engine and index storage shared index]
    Bench_and_explorer_UI --> Host_effect_gateway[Host effect gateway guarded effect admission]
    Host_effect_gateway --> N[Qualified native operation]
    N --> O[Independent outcome observation]
    O --> Bench_and_explorer_UI
    E[Source editor and Explorer] --> Semantic_lookup_service[Semantic lookup service semantic facts]
    E --> DocType_Inspector[DocType Inspector Inspector and graph]
    DocType_Inspector --> Semantic_lookup_service
    DocType_Inspector --> T[Existing Tests owner]
    DocType_Inspector --> X[Explicit live vs. workspace comparison]
    X --> Site_workbench[Site workbench workbench]
    Site_workbench --> Live_site_bridge[Live site bridge authorized acquisition]
```

The diagram shows how site and Bench operations, Explorer navigation, Inspector queries and explicit live comparison share the same services. The webview manager owns view creation and disposal; source-only inspection has no implicit path to live acquisition. A native operation receives a captured, authorized intent and cannot be redirected by a subsequent UI selection.

```mermaid
sequenceDiagram
    actor U as User
    participant V as Current view
    participant G as Host effect gateway admission
    participant N as Qualified native adapter
    U->>V: Review exact target and operation
    U->>V: Explicit confirmation
    V->>G: Captured intent
    G->>G: Revalidate trust, scope, capability, lease
    alt admitted
        G->>N: Dispatch captured operation
        N-->>G: Actual terminal receipt
        G->>G: Reconcile outcome, retain lease until exit
        G-->>V: Attributed outcome
        V->>V: Reject stale projection publication
    else rejected before dispatch
        G-->>V: Rejection, no dispatch
    end
```

## Feature behavior and integration

### Bench discovery and cross-app imports

Use the host session manager for Bench discovery and the shared SQLite index for source lookups. Do not maintain a separate TypeScript index or recursively crawl imports. Resolve workspace URI through owning extension host, canonical root and authorized ancestry; distinguish nested app path, Bench candidates, source-only root, unavailable or ambiguous. Require explicit root choice when more than one valid Bench is possible; do not select by basename or silently widen workspace.

Symlink resolution must be qualified on same host and remain within authorized root; deny escape. Remote WSL/SSH/container path identities are host-specific, never convert remote URI into a local execution path. Display detected interpreter and import roots as a reviewable suggestion from observed app/Bench environment, including unknowns; do not mutate Python/Pylance user settings or environment, install tools or claim Pylance integration from server extraPaths alone.

If native Python tooling unavailable, retain supported source-only features; no false import resolution. If host disconnects, revoke remote action eligibility and show unavailable/partial; source-only for still authorized captured data, no local fallback. Reuse compatible analysis session and enforce Resident host analysis sessions cold/resident caps; busy is explicit, no eviction of active worker or user-owned terminals. Installed platform/ABI, path case and interpreter behavior require independent qualification; no blanket support claims.

### Site selection and the status bar

The host session manager owns the selected context; the Bench UI presents it in the status bar and picker. A site key is host + canonical Bench + exact native site identity, never display name alone. Status shows Bench/site and separately observed CLI default (unknown when unavailable). Selection commits only after authorized scope/current generation and actual discovered site validated; cancel preserves current selection.

It changes editor context generation, clears stale dependent projections and reissues qualified reads, without invoking bench use or setting any CLI/global config. Native default change is a distinct explicit reviewed Host effect gateway action, guarded by target and observed currentness; verify the default independently before showing success.

No implicit default change on editor switch, even if default differs. Removed site invalidates selection with explicit unavailable state and no silent alternate. In-flight effects remain bound to captured target; reject stale responses for current projection, report actual terminal status under original target. Selection never grants site access, switches credentials, starts a second same-root index or triggers live workbench reads. Source-only context shows unavailable site and disabled site effects.

### Creating and removing sites

Reuse Bench and explorer UI discovery/native site actions and Host effect gateway admission; Host session manager owns selected context, not the Bench default. A captured intent identifies host, canonical Bench root, site key, capability snapshot, requested DB type, optional app IDs, explicitly requested default/selection choices, confirmation and observed revision.

Preview validates a single site name using the qualified native grammar plus canonical containment in that Bench's sites directory (reject separators, traversal, shell metacharacters, existing path, ambiguous symlink and unknown capability); use argv/native qualified adapter rather than interpolated shell. A new site is displayed as created only after successful native command AND independent rediscovery of exact site; missing discovery or partial directory/DB/app result is indeterminate/partial, not success.

Preserve editor selection and CLI default unless explicitly requested and independently verified; optional install is a reviewed distinct effect under App Management, not implicit. Password input is request-local or qualified secret transport only, never command display, output, history or telemetry; no unqualified secret transport. Drop requires fresh exact disposable target confirmation, rediscovery and identity check; no broad wildcard, force, automatic backup deletion or rollback.

Cancellation before dispatch means no effects; after possible dispatch reconcile independently, retain lease to actual exit. Existing native add-to-hosts evidence uses shell interpolation and sudo; separate preview of exact site/host mapping only, no automatic sudo/host mutation. Conflicting/existing mapping, remote mismatch or denied privilege blocks; qualified least-scope host mapping is separately explicitly authorized; no claimed support merely from upstream command presence.

### Site configuration and modes

Use Bench and explorer UI read projection and Host effect gateway guarded site-only mode effect. Distinguish observed effective mode, explicit site override and observed inherited provenance; absent/unparseable values are unknown unless qualified merge/default proves them.

Never infer state from toggling a checkbox or raw command exit. Preview exact desired value for developer_mode or maintenance_mode, current site and provenance; no global config edit or generic config API. Qualify native set-config parsing/value and maintenance capability before dispatch; reject malformed config, stale state, denied permission, unsupported capability and global scope.

Read only the mode values and explicitly allowed nonsecret config projection; unrecognized nested fields or unexpected output omitted; never forward raw show-config to terminal, webview, telemetry, logs or durable cache. Redact before any retention; if qualified acquisition cannot ensure that, withhold config projection. Re-observe scoped effective value and actual status; failure/timeout/partial must not be displayed as success.

Switch to another site changes projection generation only; captured in-flight effect stays on old site and its late response cannot overwrite new site's mode.

No default/site selection mutation from mode toggling.

### Development process lifecycle

Reuse Resident host analysis sessions captured host/root and Host effect gateway effect gateway with Bench and explorer UI native task/status projection. Server control means Bench development process group, not language-server restart. Require qualified development profile and start capability; production restart is blocked unless separately authorized and qualified, not implied by development restart. Preview exact host/root, process operation and impacted sites; validate current trust, capability and conflict lease at dispatch.

Model starting, running (positive observed owned identity/readiness), stopping, exited, failed, disconnected/unknown and indeterminate after possible dispatch. Command launch or terminal existence alone is not readiness.

Use qualified group identity including host, process start identity and owned descendants; stop only provably owned group, not a matching PID/name/port or user terminal. Persistent process groups limits four managed groups host-wide and one start/watch group per Bench; no duplicate start or unsafe attach. Port conflict reports occupied/unknown without killing the occupant.

Restart is separately explicit stop then start only after actual owned exit and fresh capability/target checks; no start after unsuccessful stop, no auto restart on disconnect. Shutdown and cleanup drain denies new work, retains resources until actual exit, no unowned kill. Route bounded redacted output through existing task/terminal ownership, no parallel process tracker. Observe external groups read-only; show source of state and generation; current selection change never retargets an existing process.

### Repository and site app lifecycle

Reuse Resident host analysis sessions scope and New App Wizard (separate UX ownership), Bench and explorer UI projection and Host effect gateway effect authority.

Keep three facts independent: canonical local repository presence/version/branch (dirty/detached/unknown explicit), observed installed-app list for each captured site, and native operation outcome. Empty/malformed/unavailable installed-app JSON without qualified complete success is unknown, not proof of absence. Preview create/fetch against exact Bench, validated app identifier/path, explicitly selected remote URL/branch and dependencies; network fetch is separate from install and requires review, no credentials in displayed URL or history.

No destructive overwrite, implicit checkout/reset, broad git cleanup or implicit fetch/install based on suggestion; protect dirty worktree. New App Wizard owns wizard form, App Management owns native app lifecycle. Validate dependency/capability and conflict domain before site install/uninstall, fresh distinct confirmation per operation, uninstall impact explicitly shown, no force or implicit removal of source repository.

Verify independent repo discovery after create/fetch and per-site installed status after install/uninstall; unsuccessful exit or incomplete observation is failure/partial/indeterminate, not success. No rollback/retry of unknown effects; refresh other-site state independently, never infer it from selected site. Respect Bench effects (four finite host effects, one mutation per Bench conflict domain), Finite subprocess output/Credential and telemetry retention output and credentials, Shutdown and cleanup actual exit. Version/branch and native command options require installed qualification.

### App creation wizard

Native wizard projection under Bench and explorer UI delegates actual app creation and independent repository discovery to App Management/Host effect gateway; Resident host analysis sessions captures host/root, current trust and capability. Collect typed app identifier and capability-supported metadata (title, description, publisher, contact, license where supported), no arbitrary shell/extra args, no guessing native options.

Draft/back/cancel and preview are effect-free; validate canonical absent destination including host filesystem collision/case/symlink semantics, supported metadata and worktree safety; review exact scope and separately confirm. Qualified native new-app adapter only (including interactive input if safely supported); unsupported or unknown capability disables create.

No credentials in strings/history, no auto cleanup of partial app or overwrite. Revalidate at dispatch; Bench effects conflict admission, Finite subprocess output/Credential and telemetry retention redacted bounded output, Shutdown and cleanup actual exit. Independent discovery must prove actual repo and metadata; failed git setup/partial artifacts report observed partial outcome, cancel/disconnect after possible mutation indeterminate pending reconciliation.

No install/open on uncertain creation. Optional site install is App Management distinct authorization and independent site observation; optional native reveal/open workspace targets verified app path, separate choice, no implicit context switch or install. Existing app worktree and other sites preserved.

### Maintenance, build and fixture export

Reuse Host effect gateway/Bench and explorer UI, Resident host analysis sessions scope; –shared patch grammar and fixture config. Search a capability-qualified recipe list, not an arbitrary shell command input. Each recipe step carries exact host/Bench, one authorized site or app as appropriate, typed validated arguments, fresh intent/confirmation and capability observation. Preview has no effects.

Migrate, reload-doc/reload-doctype, clear-cache, clear-website-cache are scoped site effects; build selected app and watch target qualified Bench/app scope; export-fixtures captures site and registered app owner.

Never infer exact installed flags from upstream presence, no generic dry-run, force, skip-failing, auto-migrate, auto-reload, auto-rerun or hidden import/sync. A recipe sequence cannot start a next step on failed, cancelled or indeterminate prerequisite; repeating captures new target and authorization. Migration checklist links source registration/phase/suffix identity and authorized observed site history separately, revision impact and Site backup, restore and clone backup link; unknown history is not pending proof.

Reuse patch and fixture contracts/parser (legacy, INI, inline and suffix); dynamic identity/stale history explicitly unknown. Reload is schema-changing effect, not inspector read. Maintenance & Build export preview shows exact registered filters, app owner and expected target set; draft placeholders not export-ready.

Reject unsupported filters, dirty/conflicting target or stale revisions, verify actual changed files/diff and independent effect outcome; if qualified native command cannot protect expected scope, withhold operation. Side-by-Side Diff (Active DB vs. Workspace Files) alone owns source/live compare, no writeback. Watch uses Persistent process groups persistent group, cancellation waits actual exit; finite effects Bench effects conflict/limits.

Verify operation-specific outcome by independent observation (e.g. migration history/schema, cache witness, asset artifact, export diff); if no qualified oracle available, report outcome unverified rather than success. Finite subprocess output drains bounded output with omission counts, Credential and telemetry retention redaction, bounded history, Shutdown and cleanup lifetime; no assumed rollback. Smart Cache & Build Nudges and Scheduler Job Helper do not execute automatically.

### Interactive Console

Reuse Bench and explorer UI native terminal and Host effect gateway launch authorization, with Resident host analysis sessions captured site/host and Environment Health Check capability observation. Offer separately qualified native Python console and backend-appropriate database console (not hard-coded MariaDB fallback). The entrypoint is an interactive arbitrary-effect session, not read-only workbench; review actual target and trust before launch.

No extra arbitrary args, automatic Python/SQL, prefilled secrets, credential-bearing command strings or captured console contents. Typed validated launch intent; qualified native terminal adapter or deny if exact argv/secret transport unavailable. Existing same-target terminal may be revealed only by explicit user choice and verified identity; closed, different target, stale context, unknown owner or remote mismatch never reused. Switching site does not redirect existing terminal.

User-owned external terminal not terminated by extension; extension-owned launch follows Host effect gateway/Shutdown and cleanup and actual exit; terminal closure explicit, no automatic re-open. Distinguish launch acknowledgement from successful native session connection; unsupported backend, absent site, untrusted workspace and disconnect report unavailable, never local fallback. Credential and telemetry retention no durable secrets or telemetry.

No duplicate notebook/query UI.

### Environment Health Check

Reuse Bench and explorer UI health projection, Host session manager/Host effect gateway authorized host capabilities and Resident host analysis sessions root selection. Health is per observed environment: interpreter, Bench executable, Python/Node/Yarn or applicable asset tool, DB backend/connectivity (socket vs TCP qualified), Redis, worker and scheduler status, with evidence source, target and observation time.

Separate absent, unsupported, denied, timeout, stale, disconnected, malformed and observed healthy/unhealthy; directory existence or prior success is not current health. No executable probes in untrusted workspace, no implicit installs/repair/credential reads or silent alternate interpreter/host. Bound read work by Live site read concurrency where live site operations apply, Finite subprocess output, Credential and telemetry retention redaction; no raw config/queue payload retention. Offer targeted repair guidance without executing it.

Scheduler enable/disable/trigger only individually qualified explicit captured-site actions, validated job identity and fresh permission; no inferred scheduler state from worker status, unknown job or disabled scheduler blocks unsupported trigger.

After command independently observe resulting status or acknowledge only the observed qualified trigger outcome; cancellation after dispatch indeterminate, no duplicate trigger. Maintenance mode routes Developer Mode; Scheduler Job Helper scaffolds only. Native Desk job/schedule/Recorder links use verified site and native route, no generic job dashboard, queue editor, purge or queue payload projection. Separate Server Control process ownership, Bench Control Panel overview and Maintenance & Build recipes; no repeated probe per view.

Bench effects/Shutdown and cleanup leases and cancellation preserve other sites.

### Bench dashboard

The dashboard reuses the existing Bench UI, shared host session, protocol client and effect gateway. Existing resident-session and per-engine worker limits apply.

No second process, health, app, site or log owner. Each row is keyed by canonical host/Bench and optional captured site, with observation generation/time, completeness and provenance; show independently observed process ownership, repository availability and per-site installation, developer mode, version and health. Source-only/offline, unsupported, denied, stale, loading, empty, partial, error and disconnected states remain distinct; unknown never healthy.

Start/stop/restart delegate Server Control; migrate/cache/build Maintenance & Build; console Interactive Console; health Environment Health Check; switch Site Switcher (Status Bar); Desk Quick-Open; recovery Site backup, restore and clone. Preview/navigation has no effect, each effect follows fresh Resident host analysis sessions/Per-engine worker admission target/authorization, no stale click retargeting. Native tree/status/QuickPick/terminal first; focused rich detail delegates existing inspector/graph only.

Native site→app→DocType navigation, keyboard focus, light/dark/high contrast, theme tokens, search/paging, error/partial state, escaped text and qualified links; if rich detail used, existing CSP and typed message/epoch guards. Repeated refresh coalesces replaceable reads, latest generation wins, hidden/disposed releases projections and subscriptions; no independent repeated probing, no cancellation of unrelated effects.

Persistent output delegates Structured Multi-Process Log Stream/Testing, debugger and logs Log stream lifetime and output (until its owner phase, existing qualified native terminal), finite effect output Finite subprocess output, paging New paged projections, view limits Host webview ownership/Webview data memory if used, New UI responsiveness target static projection, Shutdown and cleanup actual-exit ownership.

No generic Desk administration or new webview required.

### Smart Cache & Build Nudges

Advisory-only projection under Bench and explorer UI, consuming existing authorized saved-file role, app/Bench/site identity, revision and dependency observations; reuse /patch identity and fixture roles. Save event does not authorize effect. Candidate role-to-recipe projection: proven schema JSON → migrate/reload review; hooks → cache/migrate review; registered patches → migration checklist; website template → website cache review; public build asset → app build/watch review; fixture declarations/files → registered fixture/migration review.

These are suggestions conditional on actual qualified capability, not proof of mandatory operation or safe migration; ambiguous role or incomplete scope produces unknown/no actionable recipe. Known matching owned active watch suppresses redundant build suggestion only; external/unknown watcher cannot prove outcome. Added/deleted/renamed path changes use proven old/new identity, not fabricated save; unsaved overlays no save prompt; dirty/untracked saved roles only with explicit uncertainty.

Coalesce by canonical context, recipe and current source revision group, maintain latest relevant evidence, distinguish sites/apps, respect existing host bounds and cancellation without new timers or numerical budgets. Explicit dismiss or review only; review delegates Maintenance & Build current target preview with fresh confirmation and no stale implicit execution.

No auto-execution in this slice, no hidden retry/queue, no automatic cache/migrate/build/export. validation and cache contracts/cache retention index and validation invalidation remains independent even if nudge dismissed. Resident host analysis sessions context, Per-engine worker admission Maintenance & Build and Server Control watch, Host metrics and event history pending bounds where applicable, New UI responsiveness target projection and Shutdown and cleanup remain controlling.

### Site backup, restore and clone

Reuse Bench and explorer UI projection and Host effect gateway effect gateway; Resident host analysis sessions site identity/trust and Per-engine worker admission Maintenance & Build/Environment Health Check maintenance/health. Site backup, restore and clone owns scoped artifact lifecycle (metadata, not a new persistent index); artifact identity binds canonical host/Bench/source site, backend/version and qualified native format, requested type, member paths and observed size/digest/completeness with observation time.

DB-only includes qualified DB/config artifacts, full additionally requested public/private files; absence of files in DB-only is not failure and never implies full backup. List only authorized artifact roots, validate containment, no symlink/traversal, stream digest checks, protect secret-bearing configuration and artifact access; only redacted metadata in panel/history. Exact native capabilities, compatible source/target backend/version, path and free space must be independently qualified; no guessed flags, remote fallback or default force/no-backup.

Backup preview is effect-free; fresh captured source and destination authorization at dispatch; native success alone not verified artifact, independently verify all requested members and record receipt. Restore/clone require explicitly selected distinct disposable target, current artifact proof, exact target/path/capability and independent capacity check; Site Management handles any separately authorized site creation, Site backup, restore and clone restores only after verified prerequisite.

Existing target overwrite only separately qualified disposable operation with exact typed target, current independently verified target backup proof and fresh explicit authorization; otherwise deny.

No source overwrite, automatic production mutation, archive extraction outside authorized scope or implicit data transfer. Recheck identities/receipts at dispatch; Bench effects one mutation/Bench, Finite subprocess output/Credential and telemetry retention bounded redacted output, Shutdown and cleanup actual exit; cancellation after possible effect indeterminate until independent reconciliation, incomplete artifacts/partial targets visible, no automatic rollback, cleanup or retry.

Success requires independent target schema/data marker and requested file witnesses with source A unchanged; DB-only no full-files claim. Keep native Desk download backup UI excluded. New paged projections paged artifact list, New UI responsiveness target static projection, Live site read concurrency if live verification reads applicable; archive I/O separately measured, no new resource limits. Installed command grammar, safe archive handling and target verification remain qualification gates.

### CodeLens `bench execute`

Reuse Editor semantic projections semantic lens provider, Semantic lookup service shared facts, Bench and explorer UI host projection and Host effect gateway/Host editor adapters guarded action route (`frappe-vscode.benchExecuteCallable`). Own semantic identities, exact ranges and proven reference classifications.

Derive only applicable lenses from known syntax/role and qualified capabilities: controller/schema source, hooks, tests, Desk; controller event handlers/references; whitelisted endpoint contract/JS callers and qualified run/debug; registered patch source/registration/history; test run/debug/rerun via Granular Execution/Inline Status/One-Click Debug Configurations (`debugpy`); report source/filter/backend via Report source explorer and coding assistance and native link via Desk Quick-Open; scheduler registration/schedule via Scheduler Job Helper/Effective Execution Chain (CodeLens & Side Panel); JSON/Jinja schema/related source.

No independent scanner, runner or live fetch on lens discovery. Capture source revision, app/root, range, semantic target and generation; lazy resolve against same identity/currentness, disable/hide stale, ambiguous or unsupported actions. Configurable visibility/density within existing settings ownership; no duplicate lenses for same intent and target. Navigation is distinct from execution.

Run lens (`▶ bench execute`, without repeating the dotted name already visible on the line below) only for proven supported indexed callable or registered patch with qualified command semantics and saved matching revision; do not treat patch execution as migration or mark history. `compute_bench_execute_lenses` and `compute_click_command_lenses` share the pure-stdlib AST parser in `python/frappe_engine/click_commands.py` (zero I/O, never imports `click` or `frappe`, also reused by `FR-CMD-001` in `rules/commands.py`). `compute_bench_execute_lenses` skips Click / custom bench CLI command definitions everywhere, while `compute_click_command_lenses` only emits `▶ bench <cmd>` (`frappe-vscode.runBenchCommand`) inside `commands.py` / `commands/` (matching `frappe.utils.bench_helper.get_app_commands`), so internal Click commands like `frappe/utils/bench_helper.py` get neither lens. `compute_bench_execute_lenses` attaches static AST-derived parameter metadata (`CallableParamKind` descriptors) as the 4th command argument. `benchExecuteCore.ts` validates user-entered values, serializes `--args`/`--kwargs` with Python-literal syntax (`True`/`False`/`None`), rejects shell metacharacters via `validateBenchArgv`, extracts traceback error lines, and formats JSON/plain responses. `benchCustomCommandCore.ts` maps Click decorators and `ParamType`s to extended `ApprovalInputKind` controls (`text`, `password`, `checkbox`, `select`, `number`, `textarea`), supports `--site`, `--help`, `--version`, and editable external-group command prefixes, executes via Tier-2 `EffectGateway` operation `'custom-command'`, scrubs entered secret values from previews/logs/output, and omits secret flags when launching the shared `launchBenchTerminal` helper (`typescript/src/commands/benchTerminal.ts`, reusing one `Frappe Bench` terminal per bench root with `{ reuse: true }`).

Both `benchExecuteCallable` and `runBenchCommand` reuse one `openApprovalDialog` handle for the entire lifecycle (`promptWithInputs` with inline validation errors, `extraAction: { id: 'terminal', label: 'Run in Terminal' }`, and an optional `infoActionLabel` linking to `frappe-vscode.showCommandDetail` in the Bench Dashboard → `setProgress` streaming redacted output → `showResult` or `showError`), while always logging redacted command/status/output to the `Frappe` Output channel and falling back to a notification with **Show Output** if the dialog is closed mid-run. Side-effecting target without qualified operation denied; cancellation after possible effect indeterminate until observation; no automatic retries. Result status is observed, not inferred from empty output. Test/debug/Desk/patch history delegate actual owners; unsupported capability distinct from empty.

New UI responsiveness target/performance and packaging contracts interactive budgets and Finite subprocess output/Credential and telemetry retention/Shutdown and cleanup effect lifecycle unchanged.

### Native app Explorer

Reuse Bench and explorer UI app explorer projection (`frappe_explorer`, with FTS5 search command `frappe-vscode.searchExplorer`), Semantic lookup service canonical source index and Host protocol client captured context. Native tree/navigation first; retain existing app/module/DocType and related file inventory without independent filesystem scan or parallel index. Identity uses qualified root/app/module/DocType/source path, not display text; source availability and installed app observations independent. Source-only workspace usable; absent Bench, no metadata, inaccessible paths, dynamic-only and custom definitions distinct.

Show actual controller/schema/form/list/dashboard/test files and authorized app metadata/site config links; sensitive config contents never enter projections. Related source kinds: list settings, indicators, dashboard transaction groups/internal/nonstandard links, exported Workspace/Page/Number Card/dashboard/report; distinguish declared relation kinds from schema links, unknown callable target or unsupported JSON unknown; no inferred visibility or ACL.

Separate native Desk and source actions, inspector entry Merged Effective Schema View, graph Interactive DocType Relationship Graph and Report source explorer and coding assistance (`frappe-vscode.openReportDetail` via `frappe/reportDetail`).

Preserve exact revision/range and authorized path at open, never guess missing files. Search and paging use existing bounds New paged projections; typed messages Non-diagnostic IPC ingress, CSP/escape, Host webview ownership/Webview data memory if rich detail, New UI responsiveness target responsiveness, teardown Shutdown and cleanup; hidden/disposed release read projections only. Keyboard navigation, focus, breadcrumbs, theme/high contrast, loading/empty/error/partial; no native Desk builder.

### Desk Quick-Open

Reuse Bench and explorer UI native navigation and Host protocol client/Host effect gateway captured context with Site Switcher (Status Bar)/Resident host analysis sessions. Project only explicitly qualified native Desk routes for list, form, Customize Form and Role Permissions, plus delegated native destinations from other owners. Route adapter uses observed version-qualified route patterns, canonical approved HTTP(S) origin and correct path/query component encoding exactly once; never construct from raw untrusted URL or credential-bearing data.

Single DocType uses qualified singleton route, child table has no standalone record route unless actual qualified native destination exists; form requires known record identity or qualified native navigation route, not fabricated record.

No site URL, denied workspace, stale target, remote port not forwarded or unsupported route: disabled with reason, no localhost/other-site fallback. Preview or source navigation does not open browser; explicit user action revalidates origin, scope and remote mapping, then native open external only.

Do not assert permissions, login or record existence from link; browser/host result distinct from page success. No login automation, live query or schema mutation; no new Desk UI. New UI responsiveness target only local projection, network/browser outside service target, existing cancellation and lifecycle contracts.

### Effective Execution Chain (CodeLens & Side Panel)

Reuse Semantic lookup service existing hook evaluator/semantic facts and exact definitions, Editor semantic projections CodeLens, Bench and explorer UI projection, DocType Inspector Hooks tab. One source-backed chain projection for controller inheritance, override and qualified extend mixins, doc_events (named, wildcard, tuple, ordered handler list), parent/child form handlers and permission hooks. Show exact registrations and definitions separately, source/app identity, applicability, event and observation provenance.

Do not flatten Python method dispatch, server event hooks and client events into a single invented total order; separate known local ordering from site-qualified active app order and actual runtime observation. Unknown installed order, conflicting overrides, dynamic registration, missing import, inheritance cycle or version-ineligible extension mark partial/ambiguous; never evaluate/import application code to discover order. Reuse source compatibility hook rules and grammar unchanged.

Workflow states/transitions/roles/conditions and role declarations, permission_query_conditions and has_permission are source navigation only; distinguish source conditions from evaluated permissions, no transition or ACL computation, no native designer. Native Desk link delegates Desk Quick-Open. Static projection offline; no implicit live read, authorized acquisition only through owning service.

Exact currentness and scope on links, bounded New paged projections/New UI responsiveness target; graph-like view only existing Interactive DocType Relationship Graph where applicable; and Shutdown and cleanup on rich projection.

No additional diagnostics or inferred runtime certainty.

### Unified DocType Inspector

Implement only the approved – read-only unified Inspector contract as a projection; no new semantic owner. DocType Inspector coordinates one captured DocType identity (root/app/DocType, source revision/overlay and optional site observation), common selection and per-context filter state across Fields, Hooks, Files, Tests, Graph. Entry from Frappe App Tree View or source; no implicit site switch or live acquisition.

Fields uses Field Autocomplete/schema merger and approved field facts, base and source-effective comparison with exact Custom Field/Property Setter provenance, presence (missing vs explicit null), additions/removals, values and order; do not infer merge precedence when app order unresolved or declare live parity.

Keep declared field flags, types, options, labels and child/Dynamic Link ownership distinct from runtime permissions. Hooks uses the effective execution-chain service; Files uses the Explorer and reference service; Tests uses the native test discovery, status, run and debug owners; Graph uses the shared relationship graph. The Inspector does not create another provider or runner.

Live diff Side-by-Side Diff (Active DB vs. Workspace Files) only after explicit authorized action, no automatic query on open/tab/refresh. Source-only, qualified live, incomplete, denied, canceled, stale, loading, empty and error distinct; late/old-context data rejected. Each row carries source kind, app/path/range where established and revision/acquisition receipt. Editor and native Desk links distinct.

No fabricated files/test status/relationship, live edits, schema builders, migration, sync or automatic effect. New paged projections paging including list alternative; New graph expansion graph owner bounds; Host webview ownership/Webview data memory view leases and memory, Non-diagnostic IPC ingress closed ingress and CSP, Live site read concurrency only explicit live reads, New UI responsiveness target static responsiveness, Shutdown and cleanup disposal. validation and cache contracts/cache retention capture/invalidation and overlays unchanged.

Keyboard tabs/focus return, breadcrumbs, theme/high contrast, accessible graph equivalent and search; no cross-context filter leakage. Existing tests must be revealed, and run/debug requires a separate qualified action; opening Tests never starts execution.

### Interactive DocType Relationship Graph

DocType Inspector owns one graph projection, reusing Semantic lookup service canonical facts and Webview lifecycle presentation. Merged Effective Schema View embeds the same projection, not a second index or graph provider. Capture qualified root/app/DocType, saved or overlay revision, selected context and generation. Node identity is canonical schema identity, not label; edges retain source, target (or unknown), declaring field/path/range, kind, direction and evidence state.

Incoming is a reverse projection of the same facts, not a newly asserted relationship. Preserve Link, Table, Table MultiSelect and qualified Dynamic Link default-derived edges; a selector default can establish a declared candidate, not a runtime record target. Unknown selector remains an explicit unresolved edge; never enumerate arbitrary DocTypes as targets. Dashboard/nonstandard relationships remain separate evidence kinds.

Preserve distinct field provenance for parallel edges; cycle/diamond traversal uses canonical visited identities and bounded frontier; self-loops are legitimate. Missing/ambiguous target does not imply no relation. Source-only operation uses existing schema/overlay facts; no live query, no app import, no inferred ACL. Graph and accessible paged list share filters and edge identity. Focus, search, recenter and expand retain captured context; selection/navigation revalidates source and authorized target, no fabricated paths.

Apply New paged projections/New graph expansion (200 visible nodes, 1,000 visible edges, accessible list 200 items/1 MiB; whole-record boundaries; opaque current-generation continuation, 32 live/60s idle); UI responsiveness and shutdown limits. Explicit partial counts/coverage; no graph-wide cap on source truth. A view change cancels obsolete layout/read work; drop late replies, hidden/disposed release heavy data/leases, no double listeners. Treat labels and closed messages as untrusted text, CSP and host scope check.

Use Additional semantic query queue Inspector / existing contracts unchanged.

### Report source explorer and coding assistance

Report and translation catalogue owns the source report projection using Semantic lookup service facts, Bench and explorer UI explorer, Editor semantic projections editor and DocType Inspector detail view.

Use Frappe App Tree View source inventory, DocType References exact semantic references, Desk Quick-Open native link, proven-versus-candidate distinction and Additional semantic query queue report CodeLens. Identity captures root/app/module/report artifact/type and revision, plus separately qualified site context; duplicate report names must not merge. Correlate actual report JSON, JS filter definitions and Python execute or SQL source appropriate to declared report type, related source/test metadata and exact ranges.

Extract literal filter names, types and required flags, qualified defaults and known consumption via proven dictionary keys/attribute or parameter roles; dynamic names, unresolved alias, indirect call, unknown grammar or incomplete source remain unknown/candidate.

Preserve no-filter distinct from unknown. A Script Report missing Python is incomplete; Query Report can use actual declared SQL without invented Python; mismatched metadata and backend must not generate confident targets. Prepared-report flag is source metadata, not evidence of a generated result or execution. Disabled report remains inspectable where source authorized; native access permission and existence remain separate and qualified, never inferred from static metadata.

Ordinary source assistance only for selected existing report and qualified source role; preview explicit insertion against current revision, apply through existing editor guard, no automatic companion file creation, no report metadata mutation, execution, SQL evaluation or site query.

No arbitrary SQL, no filter dashboard or report builder. Native Desk report creation/run only explicit Desk Quick-Open qualified navigation, not an embedded runner; deny wrong site, unknown route/permission when required, never bypass or silently switch. Browser dispatch is not report success; huge results, timeout and prepared output are native-owned, no result ingestion. Paging, UI responsiveness and shutdown limits apply to static source projections; no new effect budgets.

No new diagnostic predicates are introduced.

### Comparing site metadata with workspace source

The Inspector delegates explicit live comparisons to the workbench. Source inspection and tab selection never fetch live metadata. See [the metadata comparison contract](live-site-workbench.md#side-by-side-diff-active-db-vs-workspace-files) for artifact identity, permissions, typed diff semantics, revision checks, export boundaries and view disposal.

## Native registration and bounded navigation

The Bench dashboard (`frappe-vscode.showBenchDashboard`), DocType Inspector (`frappe-vscode.openDocTypeInspector`), DocType Relationship Graph (`frappe-vscode.showDocTypeGraph`), and Live-Site Workbench share one unified code-split React webview frontend (`dist/webview/frappe-webview.js` + `dist/webview/frappe-webview.css` + 4 lazy per-view chunks `view-bench-dashboard.js`, `view-doctype-inspector.js`, `view-doctype-graph.js`, and `view-site-workbench.js`, scoped via `localResourceRoots` under strict nonce CSP and `retainContextWhenHidden: false`). The shared pure HTML shell (`typescript/src/views/webview_shell_html.ts`) is mounted once, preloads the active view chunk in parallel with `<link rel="preload" as="script" nonce="...">`, bootstraps `__webpack_nonce__` from `document.currentScript.nonce` and `__webpack_public_path__` from `data-asset-base`, and streams generation-bound `WebviewSession.postProjection` updates while preserving view state via `vscode.getState()/setState()`. All incoming Bench Dashboard messages are validated against the closed `DashboardActionKind` protocol (`typescript/src/views/bench_dashboard/protocol.ts`) before delegating to the shared `BenchWorkflows` service (`typescript/src/features/bench/benchWorkflows.ts`), which is also shared by the Command Palette QuickPick fast paths (`typescript/src/features/bench/benchQuickPicks.ts`) and records bounded recent operations in `ActivityRing` (max 20 entries). All bench effects continue to execute exclusively through C16 `EffectGateway`. The native Explorer `frappe_explorer` lazily expands paginated `frappe/get_data` projections (`app-summary`, `children` for `app:*`, `module:*`, `doctype:*`, `hooks:*`, `hook:*`, and `search` over SQLite FTS5 across all 6 `EntitySearchKind` categories in `python/frappe_lsp/get_data.py`), reusing `WorkspaceState` (`app_kinds`, `merged_hooks`, `traced_hooks`, and effective `DocTypeField.is_custom` / `source_app`) without a second index or full-workspace mirror. Pure view chrome (`computeExplorerViewChrome` in `typescript/src/explorer/frappeExplorerCore.ts`) synchronizes `TreeView.description` and `TreeView.message` across loading, background source indexing, error, empty-bench, zero-match, active-filter, and category-summary states (`All`, `DocTypes`, `Reports`, `Hooks`), while `view/title` (`frappe-vscode.setExplorerCategory`, `frappe-vscode.searchExplorer`, `frappe-vscode.clearExplorerFilter`) and `view/item/context` inline hover actions keep the Command Palette compact at 20 visible top-level commands. `frappe-vscode.openDocTypeInspector` opens the single-instance source-only React Inspector (`view-doctype-inspector.js`), backed by `frappe/doctypeInspector` with opaque navigation tokens and progressive field-table windowing. `frappe-vscode.showDocTypeGraph` renders `view-doctype-graph.js` with dynamic non-clipping SVG layout, zoom/fit controls, and binds `getAuthorizedRoots(activeBenchRoot)` when opening source locations. Commands are registered once after their actual handlers exist, and every contributed command's reachability (Command Palette, menus, Quick Menu, or contextual surface) is enforced by `build/verify_package.py`; views report loading, incomplete, unavailable and empty distinctly.

Registered host commands for this domain:
- Quick Menu & Site/Bench workflows (`registerBenchFeature` → `BenchWorkflows` / `benchQuickPicks`): `frappe-vscode.showQuickMenu`, `frappe-vscode.switchSite`, `frappe-vscode.manageSite`, `frappe-vscode.manageApps`, `frappe-vscode.checkEnvironmentHealth`, `frappe-vscode.serverControl`, `frappe-vscode.benchMaintenance`, `frappe-vscode.benchMigrate`, `frappe-vscode.benchBuild`, `frappe-vscode.benchClearCache`, `frappe-vscode.benchConsole`, `frappe-vscode.configureWorkspaceLspApps`, `frappe-vscode.configureSiteLspApps`.
- Explorer, Desk & DocType item actions (`registerInspectorFeature` / `registerEditorFeature`): `frappe-vscode.findDocType`, `frappe-vscode.refreshApps`, `frappe-vscode.searchExplorer`, `frappe-vscode.setExplorerCategory`, `frappe-vscode.clearExplorerFilter`, `frappe-vscode.openInDesk`, `frappe-vscode.openDocTypeController`, `frappe-vscode.openDocTypeClientScript`, `frappe-vscode.openDocTypeSchema`, `frappe-vscode.copyName`.

Test activation, permissions and keyboard behavior in the installed extension before claiming support. See [protocols](protocols.md#bounded-source-projections-and-private-routes).

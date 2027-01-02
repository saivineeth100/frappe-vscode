# Live-site workbench internals

The workbench owns these views. It uses the live site bridge, semantic lookups, guarded effect gateway and shared webview lifecycle.

[Developer home](README.md) · [User guide](../docs/live-site-workbench.md)

The site workbench (`C23`) owns live-site workflows only: `.frappenb` notebook (`F066`), Quick Record Peeker (`F067`), Live vs. Workspace Metadata Diff (`F069`), and Authorized Endpoint HTTP Workbench (`F080`). (Static SQL Preview `F068` is purely static and owned by [Editor intelligence](editor-intelligence.md#static-sql-preview-f068) under `C12`/`C07`.) The live-site bridge (`C15`) acquires data only for an explicitly authorized site and principal. The host effect gateway (`C16`) admits operations, the semantic lookup service (`C07`) supplies immutable source facts, and the webview shell (`C20`, `retainContextWhenHidden: false`) manages view lifecycle. Live data never enters the static source index.

**In this guide**

- [Separate source and live paths](#separate-source-and-live-paths)
- [Notebook: explicit per-cell execution](#notebook-explicit-per-cell-execution)
- [Peeker permissions and continuation](#peeker-permissions-and-continuation)
- [Static query construction preview](#static-query-construction-preview)
- [Metadata comparison](#metadata-comparison)
- [HTTP intent and terminal status](#http-intent-and-terminal-status)
- [Feature behavior](#feature-behavior)
- [Verification approach](#verification-approach)
- [Resource and capability limits](#resource-and-capability-limits)
- [Native notebook and private transport](#native-notebook-and-private-transport)


## Separate source and live paths

```mermaid
flowchart TD
    User[Explicit user selection] --> Context[Captured authorized context and source revision]
    Context --> Kind{Selected workbench action}
    Kind -->|Static preview| Facts[Semantic lookup service proven source, schema and binding facts]
    Facts --> Compile[Qualified pure descriptor compiler]
    Compile --> Projection[Site workbench bounded read-only projection]
    Kind -->|Record or metadata read| Read[Host effect gateway admission for qualified bounded live read]
    Kind -->|Cell or endpoint effect| Review[Review exact target, source / args and effect class]
    Review --> Confirm[Explicit confirmation and current intent]
    Confirm --> Effect[Host effect gateway finite effect admission and conflict lease]
    Read --> Bridge[Live site bridge qualified transport / principal]
    Effect --> Bridge
    Bridge --> Server[Actual target and server permission enforcement]
    Server --> Result[Observed result and independent effect receipt]
    Result --> Sanitize[Bounded framing and Credential and telemetry retention redaction]
    Sanitize --> Projection
    Projection --> Current{Current context and generation?}
    Current -->|Yes| View[Webview lifecycle inert native view]
    Current -->|No| Stale[Withhold stale publication; attributable terminal status only]
    Facts -.->|No live records| Index[Shared static index]
```

## Notebook: explicit per-cell execution

```mermaid
sequenceDiagram
    actor U as Developer
    participant N as Site workbench notebook projection
    participant G as Host effect gateway effect admission
    participant B as Live site bridge qualified bridge
    participant H as Actual developer context
    U->>N: Open/edit/save cell source
    Note over U,N: No execution on open/save/reconnect
    U->>N: Select single cell and preview
    N-->>U: Captured digest / site / principal / effect class
    U->>G: Confirm exact current cell
    G->>G: Revalidate trust, capability, authority and finite effect lease
    alt Admitted
        G->>B: Dispatch captured cell only
        B->>H: Qualified isolated execution
        H-->>B: Bounded observed output and effect evidence
        B-->>N: Redacted inert output or typed omission
        opt Cancel after dispatch or loss
            U->>G: Request cancellation
            G->>G: Mark potential indeterminate effect, no rollback claim
        end
        B-->>G: Actual terminal receipt / reconciliation
        G-->>N: Current attributable result or retired status
    else Rejected or canceled before dispatch
        G-->>N: Zero dispatch
    end
    Note over N,H: No implicit globals, output persistence or auto retry
```

## Peeker permissions and continuation

```mermaid
flowchart TD
    Select[Explicit DocType, fields, finite N, order] --> Qualified{Qualified schema kind and permission-aware API?}
    Qualified -->|No| Unknown[Unsupported / unknown]
    Qualified -->|Yes| Gate[Host effect gateway live read admission]
    Gate --> Server[Live site bridge actual server row and field authorization]
    Server --> Page[Qualified deterministic whole-record page]
    Page --> Status{Observed coverage and outcome}
    Status -->|Denied / incomplete / oversized| Issue[Typed denial / partial / narrower projection]
    Status -->|Complete authorized page| Redact[Redact before retention]
    Redact --> View[Rows + scope + actual order + coverage]
    View --> Next{Explicit continuation?}
    Next -->|Yes| Check[Validate cursor context / principal / fields / order / generation / lifetime]
    Check -->|Current| Gate
    Check -->|Expired or stale| Issue
    Next -->|No| Release[Dispose cursor and view on closure]
```

## Static query construction preview

```mermaid
flowchart TD
    Expr[Exact current source expression] --> Parse[Proven parser and registry binding]
    Parse --> Shape{Supported static structured shape?}
    Shape -->|No| Unknown[Explicit unsupported / unknown]
    Shape -->|Yes| Schema[Proven identifiers and dialect / version]
    Schema --> Descriptor[Bounded literal descriptor]
    Descriptor --> Pure[Qualified pure SQL compiler]
    Pure --> SQL[SQL template]
    Pure --> Params[Separate parameters; redact values]
    SQL --> View[Provenance + coverage + permission caveat]
    Params --> View
    View --> NoExec[No query / EXPLAIN / import / eval / notebook fallback]
```

## Metadata comparison

```mermaid
flowchart LR
    Mode[Explicit base or source-effective mode] --> S[Semantic lookup service source revision and provenance]
    Intent[Explicit qualified live acquisition] --> Gate[Host effect gateway authorized metadata read]
    Gate --> L[Live site bridge live receipt and permitted coverage]
    S --> Match[Artifact-specific qualified identity mapping]
    L --> Match
    Match --> Compare[Typed normalization and order-aware diff]
    Compare --> Coverage{Complete authorized coverage for identity?}
    Coverage -->|Yes| Diff[Observed changes / presence / order / source-only / live-only]
    Coverage -->|No| Unknown[Denied / omitted / stale / unsupported is not absence]
    Diff --> Native[Captured native read-only diff]
    Unknown --> Native
    Native -->|Explicit refresh| Intent
    Native -->|Explicit registered fixture export review only| Export[`fixtures` export configuration / Maintenance & Build guarded owner]
    Native -->|Close| Dispose[Dispose captured view state]
```

## HTTP intent and terminal status

```mermaid
sequenceDiagram
    actor U as Developer
    participant W as Site workbench endpoint preview
    participant G as Host effect gateway gateway
    participant C as Live site bridge credential / transport boundary
    participant S as Actual authorized endpoint
    U->>W: Inspect qualified source endpoint
    W->>W: Resolve effective route / verb / binder / revision
    W-->>U: Masked preview with exact target / args / effect class
    U->>G: Explicit confirmation of single-use intent
    G->>G: Revalidate site / principal / epoch / body / contract
    alt Valid unused current intent
        G->>C: Admit exact request under applicable lease
        C->>S: One qualified request, no redirect follow
        S-->>C: Actual status and bounded body
        C-->>W: Redacted response and separate effect evidence
        alt Lost response / canceled after dispatch / partial
            G-->>W: Indeterminate pending independent reconciliation
        else Terminal observed
            G-->>W: Attributable terminal status
        end
        Note over G,C: Actual terminal evidence governs lease release
    else Stale / replay / unauthorized / canceled before dispatch
        G-->>W: Reject, zero request
    end
    Note over W,S: HTTP status alone does not prove business outcome
```

Apply the [shared resource limits](architecture.md#resource-limits) to paged results, view memory, IPC, live reads, Bench effects, subprocess output, credentials and source acquisition. A metadata-read timeout is not a general notebook or HTTP timeout. Arbitrary cells and endpoints that are not proven read-only retain the Bench mutation conflict guard. The following feature details explain how these limits apply.

## Feature behavior
### Site-Connected Scratchpad / VS Code Notebook (`.frappenb`)

The workbench owns notebook presentation. The authorized site bridge acquires live results, the effect gateway admits execution, and the native notebook lifecycle owns the serializer, controller and disposal. Generic Python notebook language selection is not proof of a registered .frappenb kernel. Candidate notebook serialization preserves workspace cell source, order and language; opening, editing, saving, selecting, switching site, reconnecting and restoring a notebook never execute a cell or replay outputs.

Capture exact authorized workspace/notebook URI, cell identity, source digest/revision, selected host/Bench/site, principal and epoch, capability, execution kind and credential reference; preview target and effect class and require explicit single-cell execution on current trusted source.

No hidden run-all, implicit preceding cells, implicit save or automatic import. Python arbitrary execution is a potentially unrestricted developer effect (including DB, filesystem/network, commit and external effects); never classify it as read-only using syntax scanning or apparent SELECT, and do not promise sandbox/rollback. Admit only explicitly authorized qualified developer execution context; ordinary workspace trust or possession of a site credential alone is insufficient.

Separate qualified read-only structured operations from arbitrary cell execution; do not route arbitrary code through peeker or static preview as a permission bypass. Use existing qualified bridge/interpreter, explicit identity/site binding before source dispatch; no raw shell interpolation or desktop/site fallback.

No implicit admin impersonation, privilege upgrade or reusable global site state. default is isolated per admitted cell request, not persistent implicit globals; do not claim cross-cell variable continuity. Any actual kernel state capability requires verified isolation and explicit context; no automatic reconnect/replay. Scope Bench effects finite effect admission including one mutation per canonical Bench; arbitrary cells conservatively count as potential mutations.

Live site read concurrency applies only to qualified bounded live reads; 30 s metadata timeout is not arbitrary-code runtime timeout. Non-diagnostic IPC ingress/Live workbench projections request cap 256 KiB; Finite subprocess output bounded streamed finite output, Live workbench projections 100 rows/1 MiB page, Webview data memory retained workbench view 4 MiB included aggregate 16 MiB, Credential and telemetry retention redaction before retention.

Never persist execution outputs, credentials or sensitive execution metadata by default into notebook serialization, index, telemetry, command history or AI context. Preserve source on user-authorized normal save; warn about secrets in user-authored source without claiming removal. Render text/structured results inertly; no automatic HTML/JS execution, rich MIME network fetch, implicit export or persistence. Unsafe/unrecognized output is omitted with typed status; distinguish empty output, partial/omitted, failure, cancelled before dispatch and indeterminate effects.

Cancellation after dispatch does not establish rollback, even if process exited; keep owned process/accounting until actual exit and reconcile observed outcome independently, no auto retry. Late results cannot populate new cell/site epoch; prior operation status remains separately attributable and redacted. Native editor/Testing and Desk console remain distinct, no duplicate general console.

Qualification must establish actual notebook host APIs, serialization, interpreter and principal binding, effect capability, transport, output classification, retention and lifecycle; no new authority from this contract.

### Quick Record Peeker (Last *N* Records)

Reuse Site workbench bounded developer detail projection, Live site bridge site bridge, Host effect gateway authorization and Merged Effective Schema View source context; live results stay separate from static schema/index. Explicit selection of resolved DocType, site/principal, fields and finite N; do not acquire rows merely on hover, open Inspector or switch site.

Known regular DocType only for the general list shape; Single, child and Virtual require independently qualified permission-aware retrieval semantics or explicit unsupported result. Never silently query physical tablename or assume parent permissions for children. Candidate last-N semantics: choose qualified recency key (creation by default only where verified), descending order plus stable unique name tie-break, and display actual order; not last modified unless explicitly chosen.

N positive integer and at most Live workbench projections page cap of 100 per request; larger requested samples use explicit continuation/page if qualified, never fetch all.

No implicit all-fields projection, wildcard, arbitrary filter strings or SQL; explicit reviewed typed fields/filters, only fields permitted by actual site policy and qualified query API.

Use permission-filtered list semantics with exact principal and server-enforced row and field permission; get_all, ignore_permissions and raw QB/SQL are not fallback. Never infer runtime permission from static field metadata, UI masks or success of schema lookup. Deny unknown permission or sensitive field projection unless an independently qualified authorized policy explicitly permits safe presentation; Credential and telemetry retention secret restrictions still apply.

Result includes exact captured context, selected field set, order and observed page coverage; zero authorized rows is distinct from denial, timeout, unknown, unsupported and partial.

Use qualified deterministic continuation tied to context/principal/field selection/order and generation with New paged projections lifetime/cap; no snapshot consistency claim if site changes between pages. Changes/revocation invalidate cursor; no automatic page reads or hidden refresh, no credential forwarding/redirect.

Enforce Live site read concurrency 2 host reads/1 per site, Live workbench projections 100 rows/1 MiB serialized whole-record page, Webview data memory 4 MiB/view including aggregate; oversized row typed issue, narrower explicit projection, no false completeness or raw truncation masquerading as record. Redact/omit before retention, do not fetch unrequested sensitive fields for client-side filtering; no raw data durable cache, AI export, hidden local DB or generic CRUD. Source-only/offline does not fabricate rows.

Native context entry and focused result, accessible paging/loading/cancel/partial, explicit qualified Desk navigation only where already authorized. Release views, tokens and leases on actual completion/disposal; stale response not displayed for current target. Qualified API, real policy, schema kind, ordering, supported pagination and resources require proof.

### Static SQL preview for `get_all` and Query Builder

Static SQL preview supports qualified structured shapes; reuse Semantic lookup service/shared source facts and Site workbench projection, no execution by preview. Selected exact current source expression/range and revision, qualified framework API binding, known schema and explicit dialect/version evidence. Source-only permitted with known qualified context; a selected site may provide separately explicitly authorized metadata through Live site bridge, never implicit connection from preview.

Build bounded structured descriptor from parsed literals and proven call chain (candidate initial read-only subset: qualified frappe.get_all with literal DocType, explicit field list, structured equality filters and bounded literal limit; qualified frappe.qb read select/from/where with known DocType and field references, literal equality parameters).

No eval/exec/import of user module, arbitrary call evaluation, runtime query builder invocation using untrusted objects, property access or implicit query dispatch; compile only a qualified pure descriptor-to-SQL route. Resolve real binding, not names alone; shadowed aliases, dynamic identifiers, unsupported filters/operators, raw SQL, query execution or mutation chains, unsupported dialect, unknown version, ambiguous receiver/metadata and incomplete parse yield explicit unsupported/unknown; do not extrapolate.

A bounded preview may represent the query-construction prefix of a supported chain only if proven and explicitly labelled; never execute a .run() or assume full chain parity. Separate SQL template and ordered/named bound values (redact sensitive values before presentation; do not interpolate or quote values into text); validated/quoted identifiers only from proven schema and dialect, distinct from values.

Show source provenance, dialect, supported shape, coverage and permission caveat: get_all bypasses permission filtering, QB is not equivalent to permission-filtered get_list; preview does not establish permission to run or SQL equivalence on unqualified server.

No suggestion to execute, EXPLAIN, benchmark or send SQL to DB, no notebook/endpoint fallback. Never leak bound parameters to logs/history/index or automatically export; sensitive values omit/redact as policy requires. Shared revision/epoch rejection, Non-diagnostic IPC ingress request cap and New paged projections/Live workbench projections/Webview data memory applicable projection bounds, no unbounded AST or result; no automatic live requests or persistence.

Report exploration may navigate the same source facts; it does not invoke the report runner. Use synthetic compiler receipts for planned tests; exact installed Frappe/PyPika dialect compilation/signatures and capability matrix require separate qualification, including golden SQL/parameter comparison via independent approved pure compilation oracle with DB execution spy zero. Unsupported shapes remain unknown, no new diagnostics or parser ownership.

### Side-by-Side Diff (Active DB vs. Workspace Files)

Reuse Site workbench for the developer diff projection, Live site bridge for explicit qualified site metadata acquisition, Semantic lookup service for immutable source facts and Webview lifecycle for view lifecycle. Merged Effective Schema View delegates here only through a separate explicit action; source-only Inspector, tab selection, opening a diff, changing filters or switching sites never silently acquire live data.

Candidate diff descriptor captures canonical host/Bench/site, principal and credential reference/epoch, artifact kind and identity (app/module/DocType or qualified native record key), selected source mode (base or source-effective), exact workspace revision/digest and live acquisition receipt, permitted fields and coverage.

Never match solely by label/path stem or assume source file and live record identity are equivalent. Permit source-backed DocType metadata and qualified Custom Field/Property Setter, Client/Server Script, Print Format, report and fixture artifact comparisons only where the version-specific identity, access policy and pure serialization mapping are established; distinguish standard vs site-only custom, disabled vs enabled scripts, and unknown contributor order. Source-only and live-effective are separate labelled sides, not a second schema store.

Compare normalized typed values using a declared artifact-specific mapping: retain missing vs explicit null vs empty, types, stable field/record identity, meaningful field order, script text and significant whitespace.

Only remove presentation/nonsemantic properties proven irrelevant by that adapter; unknown/unmapped values reported without fabricated equivalence. Candidate stable diff ordering follows canonical identity then field key with explicit order-change entries for order-sensitive lists; duplicates/ambiguous mappings yield unknown rather than last-wins. Added/removed are asserted only if both sides have complete authorized coverage for that identity; denied, omitted, unknown, incomplete, stale or unsupported is not absence.

Timestamp/revision evidence and optional qualified timestamp filters use explicit field/timezone and scope; filtered coverage is not whole-artifact parity. No last-modified timestamp alone establishes content equivalence or atomic snapshot. Capture source revision and live receipt (revision if qualified); if either changes before publication or later conflict is independently observed, mark stale or discard current projection, explicit refresh/reacquire under new intent.

No automatic polling or cross-context reuse; do not promise live snapshot consistency where revision unavailable. Never import/execute inspected script or template. No raw SQL or admin fallback, full secret/config payload, hidden field retrieval, live cache in static index or durable live source mirror.

Live read requires workspace trust, exact authorized site/principal, field/object permission at server, capability and explicit intent; use Live site read concurrency max two host reads/one per site and 30 s metadata bound, New paged projections 200 items/1 MiB whole-record pages and scoped continuation, Host webview ownership/Webview data memory/Non-diagnostic IPC ingress view/ingress limits, Finite subprocess output bounded bridge output, Credential and telemetry retention redaction before buffering, User data and source scope source byte gate.

Unknown or denied access is distinct from authorized empty. Native editor read-only diff and explicit qualified Desk Quick-Open native Desk link (not a native builder); use inert rendering and keyboard access, provenance/status per side and no edit/apply/sync/import/migrate affordance.

If qualified native diff content provider is used it must serve only captured read-only projection, reject arbitrary URI/site overrides, and dispose its state; never create writable temp files or fetch on provider open. export review delegates to already approved `fixtures` export configuration/Maintenance & Build registered fixture scope and conflict-protected explicit export workflow with independent changed-file verification; diff/export review/cancel itself has zero effects.

No new export permission. Release reads only on actual exit; cancel/dismiss and site switch prevent stale publication, dispose retained pages/cursors/credential references. Qualify exact artifact mappings, permission semantics, version/revision receipts, native diff API, timestamp meaning and resource behavior; synthetic fixtures below do not establish live parity.

### Authorized endpoint HTTP request workbench

Reuse Whitelisted Methods in JS/source endpoint metadata (proven dotted/controller identity, whitelist/verbs/forwarding and effective override), Whitelisted API Pair scaffolding only, Site workbench request preview, Live site bridge scoped transport, Host effect gateway effect gateway, Webview lifecycle native focused workbench and Resident host analysis sessions context.

Source contract inspection is read-only and may show non-whitelisted or unresolved definitions; invocation requires independently qualified endpoint identity, selected site/host/user, actual whitelist and supported verb, effective override including Server Script status and controller forwarding/record context where applicable, route and serialization capability.

Never infer runtime permission from source decoration or signature, assume controller method equals dotted endpoint, or auto-enable guest or switch to Administrator. Unknown or stale override/forwarding/verb/record binding blocks send until qualified; no speculative fallback. Candidate intent captures canonical site origin and transport identity, principal/credential reference and epoch, contract/source revision, qualified effective route and verb, exact validated typed argument names/values and record selector if required, request body digest/encoding/content type and potential effect classification.

Show exact target, method, reviewed args with sensitive values masked, qualification/permission caveat, and effect notice. Missing required args or unsupported shape blocks; defaults/optional/explicit null are distinguished only according to qualified binder, no invented args or hidden type coercion. URL constructed only from captured authorized origin plus qualified route with encoded path/query components; no user-controlled raw URL, host/header/auth override, arbitrary CRUD, raw shell or generic request replay.

Headers limited to qualified protocol requirements; credentials request-local from existing secret broker, never in query, preview, saved request, history, logs or copied output. Refuse unqualified TLS/transport and redirects (including same origin; no follow with auth), cross-host/site route or principal mismatch.

GET does not prove no effects: unless qualified read-only semantics independently established, classify invocation as potential mutation, use Bench effects finite effect admission and canonical Bench conflict lease; Live site read concurrency only independently qualified live reads, no new caps or generic timeout assumption.

Require fresh explicit confirmation per actual send, revalidate trust/target/principal/credential/contract/source/args/body at admission, consume intent once; double-click/replay, changed source/args/site/override or revoked credentials require new preview and confirmation, no automatic send, retry or replay from metadata, panel open, reconnect, AI/MCP, transport failures or HTTP redirect. Server enforces real authorization; never treat a 2xx alone as business success or infer absence of side effects from errors.

Return observed transport/status, typed response or bounded redacted text, coverage/omission and attributed effect status separately; classify malformed/unsupported content, partial body and unknown business effect distinctly, no execution of HTML/JS, automatic external fetch, arbitrary raw response retention or saving secrets.

Non-diagnostic IPC ingress closed envelope and Live workbench projections body cap 256 KiB, streamed endpoint response at most 1 MiB retained, Webview data memory 4 MiB/view including aggregate 16 MiB; Finite subprocess output applies if qualified bridge subprocess; Credential and telemetry retention redact before retention incl split markers, refuse sensitive formats where safe redaction unavailable.

No truncation prefix parsed as complete. Timeout/cancel after dispatch, lost connection or partial server result = indeterminate effect until independent authorized reconciliation; no rollback assumption, automatic retries or release of owned transport/lease before actual terminal receipt. Cancel before dispatch zero request. Discard stale publication to new view/site/epoch, preserve only attributable redacted terminal operation status; dispose listeners/tokens/cursors.

Explicit qualified native Desk route remains Desk Quick-Open; workbench cannot create/expose endpoints, manipulate permissions or become generic Desk CRUD client. Actual endpoint/controller/override resolution, HTTP methods and request serialization, principal/TLS/transport, safe redaction, real side-effect oracle and resource behavior require qualification. Synthetic route and response shapes below are test descriptors, not production Frappe API guarantees.

## Verification approach

The following examples show inputs and expected outcomes for integration and regression tests. They are illustrative, not executed results.

### Worked verification examples

**Example:** N0 parse two cells C1/C2 and serialize source without running

Expected: Preserve identity/order/source and ordinary saved bytes semantics; zero dispatch or stored outputs.

**Example:** N0 cancel before dispatch, after dispatch before completion, after observed commit variants

Expected: Before no effect; after indeterminate until independent reconciliation, no rollback claim or retry; retain lease until actual exit.

**Example:** Qualified installed VSIX disposable A/B with distinct developers, explicit C1 benign read and separately authorized effect variants, cancellation

Expected: Independent site/principal and effect before/after oracle; no B mutation, no auto run; exact output/exit and residual effect report.

**Example:** P0 known regular Sales Invoice, select name and creation, N=2, A alice

Expected: Intent exact DocType/fields/N/principal; no request during selection.

**Example:** P0 explicit next-page cursor on stable synthetic dataset

Expected: Same captured fields/order, independent expected next rows; no automatic fetch or duplicates in unchanged fixture.

**Example:** Qualified VSIX two disposable sites, distinct row/field permission matrix, stable independent record oracle

Expected: Actual server authorization and expected sorted projection, zero unintended writes, no leakage or wrong-site display; cleanup receipts.

**Example:** Q0 exact bound get_all literal descriptor and synthetic dialect D1

Expected: Pure descriptor output equals independent fixture SQL template and params; zero DB/bridge/eval.

**Example:** Q0 requested get_all preview under limited principal, QB alternate

Expected: Visible bypass/non-equivalence caveat, no permission certification, no request to run or get_list substitution.

**Example:** Qualified VSIX pinned Frappe/PyPika and dialect(s), two disposable contexts, independent pure compilation oracle and DB spy

Expected: Compare exact supported shape SQL and parameters to independent qualified pure oracle, no SQL execution or unqualified dialect claims; unsupported variants typed unknown.

**Example:** D0 compare exact source-effective S1 and live A/L1 with qualified coverage; use fields customer, amount, notes, extra_live, old_source and display order

Expected: Match by typed field identity; amount=changed 10→12; notes missing→null distinct; extra_live live-only, old_source source-only; customer unchanged; explicit order change, base S0 remains separate.

**Example:** D0 authorized empty complete side vs offline, timeout, malformed, denied

Expected: Only complete empty supports absence; each failure/unknown has distinct status, no false empty success.

**Example:** Installed qualified VSIX, two disposable sites with known source/live artifact variants, independent permission/metadata and before/after file+DB witness

Expected: Compare exact differences, provenance, denial/stale and native Desk route; all compare/preview/cancel operations zero writes; export separately verified via Maintenance & Build only.

**Example:** H0 preview qualified synthetic dotted endpoint, POST, args customer=C1, limit=2, A/alice

Expected: Canonical authorized route, exact typed args and redacted target preview, potential effect; zero transport before explicit send.

**Example:** H2 two sites/principals; A allowed and B denied server policy, request with selected authorized B identity

Expected: Only selected request, actual server denial displayed; no A or Administrator fallback; no unauthorized result/effect and no retry.

**Example:** Installed qualified VSIX, two disposable sites, actual endpoint variants including controller and qualified override, distinct permissions and independent request/effect observer

Expected: Observe exact origin/method/user/args/response/redaction and server permission; verify denial, missing args/wrong verb, replay/cancel/timeout and no unintended site effects; all sends explicit; no production execution.

## Resource and capability limits

## Native notebook and private transport

The native `.frappenb` serializer/controller (`frappe-vscode.notebook` / `frappe-vscode.notebook.controller`), clickable active-site / session-revoke / duration cell status bar (`FrappeNotebookCellStatusBarProvider`), new-notebook command `frappe-vscode.newSiteNotebook`, toolbar source-only exporter `frappe-vscode.exportSiteNotebook` (nbformat 4.5 `.ipynb` or Jupytext `# %%` `.py`), and hidden pill command `frappe-vscode.revokeNotebookSession` preserve cell IDs, language and source only. Confirmation uses `openApprovalDialog().promptWithInputs` with an unchecked-by-default 15-minute `trustSession` checkbox backed by `NotebookSessionApprovalStore` (scoped to notebook URI + host + bench + site, revoked on close, site/bench switch, trust loss, expiry, or pill click; Workspace Trust and bench locks are still checked on every run).

Pure shared leaf `typescript/src/notebook/tablePayload.ts` defines `NOTEBOOK_TABLE_MIME` (`application/vnd.frappe-vscode.table+json`), `NotebookTablePayload` (`records`, `tuples`, `key-value`, `scalars`, `dataframe`), CSV/JSON/Markdown exporters, and chart series helpers. `ISOLATED_CELL_HARNESS` exposes `display(value, title=..., columns=...)`, normalizes Frappe return shapes into bounded columnar payloads (`MAX_NOTEBOOK_TABLE_ROWS = 500`, `MAX_NOTEBOOK_PAYLOAD_BYTES = 768 * 1024`, setting `truncated` + `truncationReason` before printing), and guarantees `frappe.destroy()` in `finally`. `NotebookOutputStreamProcessor` separates plain stdout/stderr (streamed live into `RedactedOutputRing`, 1 MiB cap) from `__FRAPPE_NB_RESULT__:` / `__FRAPPE_NB_ERROR__:` marker lines so JSON envelopes are parsed **before** recursive key/string secret masking (preventing regex replacement from corrupting JSON syntax). The custom zero-messaging `frappe-vscode.table-renderer` (`dist/notebook-renderer/renderer.js`, Shadow DOM + `CSSStyleSheet` + strict `createElement`/`createElementNS` + `textContent`, zero `innerHTML`/`text/html`) renders interactive sorting, filtering, column visibility, pagination, row detail drawers, copy CSV/JSON/MD, JSON view, and pure SVG bar/line charts alongside `text/markdown` and `application/json` presentation fallbacks. Starter cells include `import frappe` for Pylance compatibility. Malformed or unsupported format cannot overwrite the original. Other entry commands are `frappe-vscode.peekRecords`, `frappe-vscode.previewStaticSql`, `frappe-vscode.compareSiteMetadata` and `frappe-vscode.openEndpointWorkbench`. The SQL preview is static.

All live operations use named private prepare/dispatch routes (`frappe/live/peekRecords`, `frappe/live/compareMetadata`, `frappe/live/prepareEndpoint` and their explicit aliases `frappe/siteWorkbench/*` in `python/frappe_lsp/live_handlers.py`), independently qualified principal/connection, exact reviewed intent and one-use ticket, not arbitrary generic RPC. User-confirmed Workbench calls (`userConfirmed: true`) are gated by explicit user confirmation and active host/site authorization rather than `frappe-vscode.mcp.allowBenchExecution`. `SiteWorkbenchPanel` mounts the shared lazy-loaded React shell (`view-site-workbench.js` under `dist/webview/frappe-webview.js`) once and streams `init`/result projections over `WebviewSession.postProjection()`. `handle_prepare_endpoint` resolves `override_whitelisted_methods` via `evaluate_bench_hooks(engine)` so override targets are previewed before confirmation; `site_workbench_core.ts` and `site_workbench/protocol.ts` enforce `MAX_REQUEST_BODY_BYTES = 256 * 1024`, `AbortSignal` cancellation (`session.createReadSignal()`), confirmation-gated Record Peeker pagination (`applyPeekResultPagination`), safe React Diff tables, and post-modal active-site rechecks.

See [protocols](protocols.md#bounded-source-projections-and-private-routes) for the closed route and lifecycle contract. No native/runtime support claim until qualified.

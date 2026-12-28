# Snippets and scaffolding - developer contract reference

Scaffolding and snippets own insertion and generation; the shared source-edit planner, parser and semantic lookups prepare reviewed edits, and the host effect gateway applies authorized operations.

[Developer home](README.md) · [User guide](../docs/snippets-and-scaffolding.md)

Standard boilerplate templates (`F022`–`F033` plus curated DX extensions) are contributed as **native declarative VS Code snippets** (`snippets/frappe-python.json`, `snippets/frappe-javascript.json`, `snippets/frappe-json.json` via `package.json` `contributes.snippets`), giving zero-latency prefix completion and native tab stops without a custom picker command. Multi-file and schema-driven scaffolds (`frappe-vscode.newPatch`, `frappe-vscode.newWhitelistedApi`, `frappe-vscode.newScheduledJob`, `frappe-vscode.generateTypeScriptInterface`, `frappe-vscode.generateFixturesSnippet`) call the single pure read-only route `frappe/scaffolds/prepare` (`C28`) and return a deterministic VS Code `WorkspaceEdit` with `ChangeAnnotation { needsConfirmation: true }` so VS Code presents its native Refactor Preview before any write occurs. Selected-buffer insertion, clipboard copying and app-file writes remain distinct actions validated against authorized workspace roots.

### Contributed native snippet prefixes (38 total)

- **Python (`snippets/frappe-python.json`, 25 prefixes):** `fwhitelist`, `fwhitelist_guest`, `fgetlist`, `fgetall`, `fqb`, `fqbquery`, `fdbsql`, `fdbget`, `fdbset`, `fdbsetsingle`, `fgetdoc`, `fnewdoc`, `fdocclass`, `fsubmithooks`, `fenqueue`, `freport`, `fmappeddoc`, `ftest`, `fdocevents`, `fscheduler`, `fcron`, `foverride_method`, `foverride_class`, `fextend_class`, `ffixtures`.
- **JavaScript (`snippets/frappe-javascript.json`, 8 prefixes):** `fform`, `fcall`, `fxcall`, `ffrmcall`, `fdbget`, `fdblist`, `fbtn`, `fbtng`.
- **JSON (`snippets/frappe-json.json`, 5 prefixes):** `ffield`, `fdepends`, `fperm`, `freportjson`, `fdoctype`.

User-facing snippet descriptions omit internal spec IDs, `fwhitelist` demonstrates record-level `doc=` permission checks, `fqb` defaults to PyPika (`frappe.qb.DocType` / `frappe.qb.from_`) while `fqbquery` retains `frappe.qb.get_query`, `fdbsql` uses `%s` parameterization, `fsubmithooks` avoids manual `frappe.db.commit()`, `fenqueue` sets `enqueue_after_commit=True`, `fscheduler`/`fcron` and `foverride_method`/`foverride_class`/`fextend_class` (v16+ labeled) are split into focused single-hook declarations, and JS `fcall`/`ffrmcall` check `r.message !== undefined` while `fxcall`/`fdbget`/`fdblist` note the required `async` function scope.

**Find a topic**

- [Independent patch scaffold integration (existing, not a replacement contract)](#independent-patch-scaffold-integration-existing-not-a-replacement-contract)
- [Full form registration boilerplate](#full-form-registration-boilerplate)
- [Version-qualified call/xcall templates](#version-qualified-callxcall-templates)
- [Version-qualified database query templates](#version-qualified-database-query-templates)
- [Custom button templates with translation](#custom-button-templates-with-translation)
- [Whitelist boilerplate - retain explicit authenticated/guest variants](#whitelist-boilerplate---retain-explicit-authenticatedguest-variants)
- [Python ORM and Query Builder templates](#python-orm-and-query-builder-templates)
- [Database value read/write templates](#database-value-readwrite-templates)

```mermaid
flowchart TD
    User[Explicit native snippet or generator selection] --> Context[Captured source, role, schema, registry]
    Context --> Preview[Pure Scaffolding and snippets/Source edit planner preview and editable stops]
    Preview --> Choice{Selected action}
    Choice -->|Native snippet| Range[Current exact buffer range and escaping]
    Range --> Insert[Native insertion; no implicit save]
    Choice -->|Copy| Clipboard[Explicit clipboard artifact and receipt]
    Choice -->|App-file effect| Gate[Host effect gateway authorization and target revalidation]
    Gate -->|Rejected or stale| Deny[No dispatch]
    Gate -->|Admitted| Effect[Qualified operation and actual receipt]
    Effect --> Outcome[Complete / partial / unknown outcome]
    Choice -->|Cancel| NoEffect[No change]
```

```mermaid
sequenceDiagram
    actor U as Developer
    participant P as Patch preview
    participant G as Guarded patch creation workflow
    participant H as Host
    U->>P: Select app, version, name and phase
    P->>P: Resolve module, grammar, exact revisions and conflicts
    P-->>U: Ordered finite plan and digest
    U->>G: Explicit confirmation and one-use ticket
    G->>H: Revalidate actual guards and targets
    alt Admitted
        loop Ordered operations within six operations / four file targets
            G->>H: Apply next reviewed operation
            H-->>G: Actual receipt
            Note over G,H: Stop on stale, failed or unknown, registration last
        end
        G-->>U: Actual outcome, including pending-save or partial state
    else Rejected
        G-->>U: No dispatch
    end
    Note over U,H: No automatic retry, migrate or patch execution
```

```mermaid
flowchart LR
    Model[Reviewed endpoint argument and return contract] --> Python[Guarded Python stub / compatible existing callable]
    Model --> JS[Matching typed JS artifact]
    Python --> Review[Exact source outcome]
    JS --> Copy[Explicit clipboard copy]
    Schema[Shared effective schema and provenance] --> Preview[Deterministic optional / nullable declaration preview]
    Preview --> Guard[Qualified target check and explicit export]
    Schema --> Drift[Read-only native Python annotation drift]
    Drift --> Native[Separate qualified native generator]
```

## Generator and snippet behavior

### Independent patch scaffold integration (existing, not a replacement contract)

Retain explicit indexed app/version/name/phase selection, existing sanitizer and exact buildPatchStub for valid reviewed inputs. Verify sanitized legal Python module segments, authorized existing app package, effective scope, source revision, actual guards and full preview before mutation.

Use patch and fixture contracts sole ordered patch grammar and existing planPatchInsertion closed request, Editor semantic projections purpose independent-patch-scaffold, ordered finite operations (max six, four file targets), exact digest, one-use ticket and receipt.

Preserve valid existing patch as open-only; valid unique matching registration same phase/suffix means create missing module/package only; ambiguous/repeated/inline/phase mismatch denies. Missing/empty registry uses both headers; legacy pre append; legacy post only reviewed conversion; preserve BOM/newline/case/comments/execution keys. Existing required descendant directory/init creation remains conditional on actual guards. Registration last; no parallel write or atomicity claim; buffer/disk mode fixed, pending-save distinct from committed.

Stop on stale/failed/unknown, report actual partial outcomes, optional identity-bound cleanup only under approved; no automatic retry, patch/migrate execution or old parser fallback. Prospective closure and cache retention/invalidation remain controlling. Diagnostic Scaffold Missing Patch File/register actions retain narrower authority; no new action ID, path permission or separate write API.

### Full form registration boilerplate

Use Scaffolding and snippets native explicit snippet insertion, shared versioned registry and context facts for DocType suggestions; retain existing handler-key completion rather than insert a second registration inside its handler object. Full form block at a suitable JS statement position includes refresh and validate with frm parameter and editable bodies, qualified other event choices only; no invented field/event or automatic insertion.

Preserve user-selected replacement span, native indentation/newline and literal escaping separately from snippet metacharacter escaping. Unknown context permits only qualified generic explicit template where safe, never guessed DocType; do not offer context-specific completion on unsupported language/role. Native tab order DocType then handler body stops then final cursor.

No duplicate insertion on cancel/stale selection or repeated delivery; explicitly requested separate insertion is not blanket deletion/deduplication of user code.

### Version-qualified call/xcall templates

Use explicit JS callback object and string overload plus async call and xcall variants only in qualified roles. Verified v15 xcall takes method, params, resolves message; do not blindly generate additional type/options from broad registry; call callback receives response, await call response message only after supported thenable is qualified.

Use args object with editable argument values; no fabricated signature/permissions; Whitelisted Methods in JS supplies proven endpoint and controller distinction, with frm.call only in proven controller context.

No implicit await at synchronous statement scope: use qualified callback template or existing async context, do not rewrite surrounding function. Escape method literal and snippet metacharacters; unresolved/dynamic method remains editable, no network probe or credential collection.

No invocation, debug, or endpoint creation during expansion.

### Version-qualified database query templates

Use JS db.get_value(doctype, filters, fieldname[, callback, parent_doc]) and db.get_list(doctype, args) only under qualified version and context; list args uses fields, filters, explicit bounded limit in example. get_value callback consumes r.message directly, await receives response then message; get_list resolves message array.

Never substitute server Python signature or pretend list result has message. Reuse DocType and field roles and capture from; single DocType case distinguishes qualified single-value API guidance without silently changing selected method or adding a new feature. Child parent context explicit only when verified; do not invent parent or bypass permission. Ambiguous field/owner and incomplete argument choice remain editable or withhold contextual variant; unknown version withhold unsupported variant.

No query executed, no SQL construction, get_all substitution, implicit site change or data cache. Native explicit snippet insertion only.

### Custom button templates with translation

Use verified frm receiver or explicit generic snippet in appropriate JS context; qualified v15 label, callback, optional group. Translate literal label and group independently with __(), not concatenate strings or translate callback; preserve raw vs cooked text and escape both JS and snippet grammar. Support ungrouped/grouped variants with editable callback and final cursor; nested callback keeps its own lexical receiver and indentation, do not infer outer frm when shadowed.

No automatic event registration, click, form save, network request or Desk action. Unknown receiver/version or unsupported language withhold contextual variant, do not insert into strings/comments.

No duplicate insertion via provider or stale action; preserve user source outside exact selection.

### Whitelist boilerplate - retain explicit authenticated/guest variants

Retain existing command and exact qualified stub for valid reviewed new function names (including Python keyword rejection beyond existing ASCII regex). Authenticated variant is recommended/default; guest is separately explicit, labeled exposure review, never automatic or inferred. Stub type annotation is an editable example, not inferred caller contract; authenticated ToDo permission check is existing example, not proof of authorization for arbitrary endpoint/data.

Guest comment is not a safeguard; approved FR-SEC-002 and related native/annotation/HTTP-effect diagnostics remain operative with current source compatibility precedence. In a current Python declaration scope, insert explicit complete block with native stops, no duplicate decorators or name collision in same scope. Existing decorated function or conflicting/incomplete signature requires user review; do not silently rewrite it.

Preserve existing clipboard route only on explicit user action with clear copied status. Existing app api.py creation/append route remains separate guarded host effect: resolve authorized indexed app, exact target/revision, check import binding, name conflicts, trust/containment/symlinks, preview exact create/append and confirm; preserve existing bytes and report actual result.

No reuse of raw fs.writeFile without those guards, no implicit save, no automatic imports into unrelated files. /CR22 patch-specific transport cannot be repurposed for API scaffold.

No new action ID, path or generalized multi-file transport permission. Actual qualification of guarded app-file route required before it is enabled; native selected insertion is independent.

No HTTP registration/test request, execution or live exposure during generation.

### Python ORM and Query Builder templates

Use existing registry and resolved schema facts for explicit native Python templates for frappe.get_list, get_all and qb.get_query; supported version/signature controls, no separate API registry. Default list choice uses get_list, explicit fields and finite page length, editable typed filter values. get_all is explicit permission-bypassing selection with visible warning and finite page length; do not imply passing ignore_permissions=False restores checks. Verified v15 get_all sets ignore_permissions=True and defaults limit_page_length to 0 if absent.

Frozen QB Engine signature lacks ignore_permissions/ignore_user_permissions/user/or_filters/db_query_compat from broader registry; use only qualified arguments and label direct query construction as not equivalent to permission-filtered get_list. Default QB template builds a read query only, does not append run automatically; no update/into/delete/for_update, raw SQL or interpolation in generated templates. List/dict filters remain structured and version-qualified, no unsupported syntax, no guessed child/linked fields or permission inference.

Unknown metadata gives generic explicitly editable template only where API is qualified; unknown API version withholds version-specific template. Preserve parser/field context and signature resolution; no live data/query on insertion.

### Database value read/write templates

Generate qualified frappe.db.get_value scalar, multi-field as_dict and reviewed filter variants, with exact v15 positional role and no-result None distinction; do not force destructuring when absent.

Use known Single metadata for get_value(doctype, None, field); optional qualified get_single_value only as existing registry alternative, not a new feature. For regular set_value use exact nonempty document name and explicit field/value or explicitly chosen dictionary; distinguish mutation from reads and warn that direct update bypasses document events and is not an application permission check.

Never default to empty/all-record filter, None name for regular DocType or filter-based bulk update; no update_modified=False, commit, ignore permissions or automatic execution. Single write uses qualified set_single_value where available rather than deprecated set_value Single form in verified v15; withhold if not qualified.

Do not auto-convert regular and Single roles, assume unknown schema or invent runtime record. Return from set_value is not document or success proof. No site lookup/DB mutation by expansion.

Preserve existing security/transaction diagnostics.

### Document retrieval and construction templates

Offer qualified frappe.get_doc(doctype, name) for known regular retrieval, get_doc(doctype) for proven Single, and distinct get_doc(mapping) / get_doc(**kwargs) new-document construction shapes. Prefer frappe.new_doc for new regular document; explicit legacy mapping/kwargs examples preserve requested overloads, labeled construction not retrieval.

Use existing schema facts to populate only proven fields, editable value expressions and correct Document receiver; no invented record name, automatic insert/save/submit/commit or ignore_permissions. Unknown Single status does not authorize one-argument existing retrieval. New_doc defaults are applied only if developer later executes code; do not claim construction performs no possible Frappe internal reads at runtime.

No runtime calls from expansion. Parent_doc/parentfield and as_dict are qualified optional roles only; do not treat dictionary output as Document receiver; no automatic child linkage or invalid field guess. Retrieval is not automatic permission checking; no permission certification, locking or for_update default. Keep

### Doc-event hook snippet and additive registration

Reuse existing HookSpec, versioned event catalogue, LSP hook cursor context and hook diagnostics evaluation/provenance. Offer a full declaration only for a proven absent module-level hook in a verified package-root hooks.py or approved explicit snippet context. In a proven existing literal map insert the selected key or event or append one handler in the correct container; use exact current source range and native insertion, preserve comments, ordering, unrelated keys and repeated original registrations.

Existing scalar handler plus a distinct selected handler needs an explicit preview of the scalar-to-list replacement; keep the original first. No overwriting key, no second effective assignment, no speculative edit of aliases, dynamic or recovered shapes. Duplicate requested registration is a no-op/review, not automatic dedup of existing handlers. Tuple DocType keys, wildcard and scalar/list/tuple handler forms retain their distinct roles; only offer a qualified literal variant when context and version prove it.

Never change tuple grouping or flatten wildcard into specific registration. Basic handler signature example def on_validate(doc, method): ... uses source compatibility-03 base positional shape; choose lifecycle event with known compatible context, event-specific forwarded shapes only where proven. Handler example is separate explicit Python insertion/preview, not automatic file creation or invocation. the complete supported-method inventory unresolved; no inferred callable inventory.

Existing HK diagnostics (including opacity, signature, event and policy rules) remain authoritative; an unknown event/version or conflicting/incomplete proof withholds context-specific template or gives explicit review, never claims unsupported from clamped default.

No automatic hook migration, site lookup, handler execution or save.

### Version-qualified scheduler frequency and nested cron templates

Use the same versioned HookSpec and direct scheduler_event cursor context. Generate frequency-specific list of dotted callable paths for all, daily, hourly, weekly, monthly and supported long frequencies; yearly/maintenance or any other names are admitted only when exact selected version/consumer evidence establishes them.

No invented maintenance key or implicit fallback to daily. For cron the outer key is cron and its value is a dict of explicit cron expression -> list of callable paths, never a list under cron or a direct frequency named by the expression.

Use a qualified simple illustrative expression (0 3 * * *) and explicit user review of schedule/timezone; no schedule activation or timing guarantee. For existing literal mapping insert a missing frequency, add distinct handler to existing list, or add new cron expression/handler at proven current nested role; never replace existing frequency or expression key, never register same job under competing schedules automatically.

Verified v15 sync identifies existing job by method; label duplicate callable across frequencies as review of conflicting intent, not guaranteed duplicate scheduling or a new diagnostic. Unknown grammar, dynamic alias, conflicting assignment or unsupported cron parser withholds qualified insertion/review. Invalid cron must not be offered as valid; exact installed parser qualification needed, no new FR-HK rule or independent cron grammar.

Scheduler target example is zero-argument callable, existing source compatibility/hook diagnostics binder remains authoritative. Scheduler Job Helper scaffold and CodeLens `bench execute` migrate/sync ownership stay separate.

No run, enqueue, migrate, worker, job registration or scheduler action from generation.

### Override and extend template version/role guards

Preserve scalar override_whitelisted_methods (original callable -> replacement) and override_doctype_class (DocType -> controller subclass) declarations, and extend_doctype_class (DocType -> ordered mixin list) only when exact framework support is qualified. Verified v15 supports scalar override consumers with last effective entry, class target must be a Document subclass; registry marks extend since 16, not evidence that any installed v16 mixin is valid. Withhold extend on v15/unknown/clamped version; do not auto-convert existing override to extend.

Reuse hook diagnostics resolved role, whitelist and invocation evidence, forwarding; do not infer signature or access from text, force guest policy or create endpoint/class definitions. Explicit preview for adding nonconflicting key or distinct ordered mixin to a proven literal map, preserve existing entry order. Competing override in same map is review, no second key; cross-app conflict/winner only through verified membership/order and chain completeness per hook diagnostics/source compatibility-05.

Unknown or opaque contributions never become known absent. Invalid class/mixin or proven noncallable target rejects context-qualified choice; unresolved target may be editable generic draft only with explicit unknown indication, not registered or certified.

Preserve supported ordered list declarations already present (do not flatten or replace); unknown version-specific winner remains unknown. No automatic class generation, import, MRO execution, controller swap, hook registration or migration.

### Fixture configuration snippet and export ownership boundary

Preserve existing HookSpec and fixture generator native QuickPick, explicit copy route and current draft shapes. Select indexed DocTypes with provenance; deduplicate presentation only when same proven identity, preserve ambiguity across apps and existing source entries. Show actual ownership scope, filters and target preview, not guessed app membership. The legacy Custom module default and empty name-in list remain editable examples, not inferred ownership or export-ready filters.

Explicitly distinguish cancel from accepted blank module; no inferred Custom Field/Property Setter additions merely from entering a module without selected target review. Use reviewed typed module/name/field/operator/value, literal escaping distinct from snippet escaping.

Preserve string items, list of items and dict forms (dt/doctype, filters/or_filters); patch and fixture contracts truthy doctype before dt and supported OR-only behavior remain normative.

Use a whole assignment only for proven absent hook; append selected reviewed item to existing exact literal list; same target different predicates may be intentional (review export path overlap); exact duplicate requested item is no-op/review, never delete/reorder originals.

No automatic merge of dynamic lists/aliases; existing filters cannot be silently widened, replaced or inferred. Empty RHS in is a present predicate shape, not absent/empty filter collection; semantics version-dependent, no FR-FX-001 change. Empty/absent filters for sensitive four types retain source compatibility-25 review; unsupported shape/unknown ownership is incomplete.

No claim of export safety merely from nonempty filter. Native insertion targets captured authorized hooks.py role; basename alone insufficient; explicit clipboard path outside eligible editor, never silent fallback following cancellation/failure. Maintenance & Build owns explicit qualified export and changed-file review; `fixtures` export configuration supplies source filter/ownership preview only. missing path, unsupported Client Script, duplicate records, dirty tree, overwritten files/failure remain independent Maintenance & Build-side qualification and no execution/overwrite from `fixtures` export configuration.

No import, migration, DB query, shell or file writes except permitted current-buffer insertion, no diagnostic action reuse or new effect authority.

### Matched authenticated endpoint and typed clipboard invocation

Reuse the existing newWhitelistedApi command and `@frappe.whitelist()` (Standard and `allow_guest=True` variants) stub/template ownership; Whitelisted API Pair adds the matching JS clipboard artifact, not a second endpoint builder. Choose unique app/package/module and exact Python function identity from current facts; validate identifier/keyword and static dotted path, import binding, insertion scope and actual version roles. The selected callable path, parameters and return contract are one shared reviewed preview model.

The fixture reuses the authenticated `@frappe.whitelist()` (Standard and `allow_guest=True` variants) name:str -> dict example with a specifically selected ToDo read permission check; do not silently attach unrelated ToDo permission to a different resource. Type only the reviewed generated contract, not an arbitrary existing endpoint's inferred runtime output.

Show typed JSDoc args and result, with explicit distinct `frappe.call` response.message and `frappe.xcall` direct resolved message; async context/response shape only if qualified, use callback variant otherwise.

Do not declare every server return always present or turn annotations into validation. Missing/failed response remains error/unknown, not a successful typed value. Original workflow creates/inserts Python and copies matched JS to clipboard; no automatic JS file creation. Existing exact compatible endpoint may be selected for reviewed copy-only reuse without duplicate definition; incompatible signature/access/ambiguous import or conflict blocks creation/certified pairing. Unknown callable scope or stale capture invalidates pair.

Authenticated-only default, permission/argument validation remain developer obligations and approved security diagnostics; guest stub is a reviewed editable draft, not certified safe; no executable paired creation for unsafe exposure. Explicit pair confirmation includes source edit and exact clipboard contents; copy only after verified source edit or explicit qualified reuse, report separate clipboard failure/unknown, never recopy or recreate automatically.

If user cancels after source dispatch, retain/report actual effect. Do not trigger generated endpoint, evaluate decorators, register routes, invoke live site or grant permissions. Authorized endpoint HTTP request workbench endpoint workbench remains separate.

### Guarded job handler and scheduler source registration

Reuse `scheduler_events` (`all`, `daily`, `hourly`, `weekly`, `monthly`, `cron`) literal registration planner and versioned HookSpec, `@frappe.whitelist()` (Standard and `allow_guest=True` variants) existing enqueue guidance only as reference, no new hook parser. Choose exact current app/module and legal unique zero-argument scheduled handler, explicit frequency and queue. Resolve only actual version-qualified frequency-to-queue policy; `_long` variants and supported default/long or cron scheduling are not universally interchangeable, queue enum alone proves no scheduler mapping.

Preview resolved queue/frequency and timezone caveat; unknown queue, unsupported combination or unresolved policy withholds executable plan. Never put a fabricated `queue` key into scheduler_events, convert cron to a direct frequency or silently switch queue; a custom queue route is not qualified by this plan unless native version-specific scheduler supports it. Cron uses nested literal map and existing qualified cron parser, no new diagnostic rule; malformed expression withholds plan.

Generate new handler stub (editable no-op) or explicitly selected compatible existing handler, and exact additive registration in proven literal hooks.py. Preserve comments, ordering and other frequencies; matching existing registration is no-op/review (do not duplicate); same method in different bucket, opaque contributions, ambiguous package, collision or incompatible existing callable block automatic merge. Verified v15 sync locates job by method; never claim duplicate job runtime or scheduler activation merely from source.

For a two-target operation show handler plus hook diff; require both guards and reliable observed outcomes before dispatch; separate create vs edit, missing parent rejects. Verified partial creation or registration error leaves actual state explicitly reported, no rollback/delete or hidden retry; refresh current source via shared services. The generated handler is never called, queued, imported, migrated, synchronized or activated by generation.

CodeLens `bench execute`/Bench Control Panel and runtime Bench owners retain all effect/queue/registration qualification. No live site switch redirect.

### Deterministic declaration projection and native Python type drift

Use the selected effective schema and exact provenance/coverage/registry generation from existing schema services, not a second index, schema crawler or native type generator. Export `.d.ts` for Desk JSDoc or external frontend consumption, no framework dependency/import or runtime code. Proposed representation: a generic partial document projection, not proof of complete runtime serialization or permission.

All properties optional because payload presence is not guaranteed by DocField reqd; preserve required metadata in preview, use `| null` when value may be null or nullability not proven absent.

Type choices require qualified serialized representation; Data/text/Link/Dynamic Link identifiers string, Dynamic Link follows proven selector for provenance only (no guessed target object or union), numeric fields number only where qualified, Check 0|1 only where qualified, dates string only where qualified, Table/Table MultiSelect resolved row interface arrays where shape qualified.

Select uses exact literal options from supported parser, including proven empty value and Unicode/quotes/escapes, no trimming or invented values; unknown choices use string only if value shape known and label incomplete; unsupported/unqualified field type uses unknown, not any. Layout fields excluded from value projection; include standard fields only if current schema/registry proves the role.

Reuse source field order; order emitted declarations by canonical identity, preserve exact field keys as JSON-escaped string property names; choose deterministic valid symbol names from selected qualified identities, explicit distinct alias choices if normalization collides or names cannot be represented, reject duplicate field keys/ambiguous owners.

One declaration per reachable proven row schema identity, finite visited graph, recursive references permitted if qualified; unknown child/coverage yields incomplete preview (unknown[] only if array shape proven), no false complete export, no unreviewed partial truncation or new limit. Explicit preview labels incomplete/unknown and shows field source mapping; no final qualified write on incomplete schema, collision, stale overlay or unsupported required type contract.

Same source+choices produce byte-identical UTF-8 LF output without timestamps, absolute paths or secrets; use existing explicit output target and exclusive creation, existing output even identical is preview/copy only until separately reviewed current-buffer edit is qualified; never automatic overwrite. Native Python inspection is read-only against recognized version-owned generated block and independently qualified native expected types; use actual version generator contract, not TS mapping or custom reconstruction.

Compare missing/stale/type-changed fields, nullable/Select/child references only where provable, navigate exact field/source spans through Field Autocomplete/DocType References. Ignore developer annotations outside owned block; malformed/multiple/unrecognized markers, unknown schema, stale overlay or unsupported generator produce unknown, not drift/diagnostic. Native regeneration only separately requested and actual native version/host effect scope qualified, with reviewed block-only effects and protection of unrelated code; if native command can rewrite unrelated source or cannot enforce exact targets/guards, withhold and provide guidance.

No auto-regeneration, new rule, custom duplicate native generator, class import/eval or permission claim.

## Shared source query boundary

Use the same authorized SQLite semantic query ports and captured active-source overlays as other consumers. Do not construct a full workspace index or a per-feature database; preserve existing exact roles, ordering, spans, completeness, permissions and feature-specific limits. Query and UI results are request-local or bounded to actual active ownership. See [source index](source-index.md#sqlite-backed-semantic-index-and-query-lifecycle).

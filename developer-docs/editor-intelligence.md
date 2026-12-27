# Editor completion, hover and navigation internals

Editor projections own the native language features; shared source analysis, authorization, semantic lookups and host adapters provide the captured facts and native presentation. The report and translation catalogue owns translation-specific projections.

[Developer home](README.md) · [User guide](../docs/editor-intelligence.md)

Editor features share the source parser, semantic registry, effective schema and symbol index. The editor projection service resolves source roles and returns bounded completion, hover, signature and navigation results; the extension host owns the native UI and guarded commands. Report and translation lookups use the same semantic facts. The editor never executes source expressions or reads live site records implicitly.

**Find a topic**

- [Qualified DocType completion](#qualified-doctype-completion)
- [Owner-aware field completion, hover and inlays](#owner-aware-field-completion-hover-and-inlays)
- [Reversible embedded-source editor projection](#reversible-embedded-source-editor-projection)
- [Method availability (`F021`)](#method-availability-f021)
- [Semantic highlighting (`F081`)](#semantic-highlighting-f081)
- [Hover, signature help, inlay hints and outline (`F082`)](#hover-signature-help-inlay-hints-and-outline-f082)
- [Static SQL preview (`F068`)](#static-sql-preview-f068)
- [Role-qualified dotted-path completion](#role-qualified-dotted-path-completion)
- [Patch grammar-aware completion and outline](#patch-grammar-aware-completion-and-outline)
- [Patch registration-to-source navigation](#patch-registration-to-source-navigation)
- [Hook registration and target navigation](#hook-registration-and-target-navigation)
- [Endpoint navigation, signature and eligibility separation](#endpoint-navigation-signature-and-eligibility-separation)
- [Exact bidirectional source reference graph](#exact-bidirectional-source-reference-graph)
- [Read-only rename-impact preview](#read-only-rename-impact-preview)

```mermaid
flowchart TD
    E[Native completion / hover / signature / navigation] --> Capture[Authorized source identity and overlay revision]
    Capture --> Facts[Shared parser and semantic facts]
    Facts --> Role{Proven syntactic role?}
    Role -->|No| Unknown[Unknown or incomplete; no guessed target]
    Role -->|Yes| Resolver[Shared registry, schema and source index]
    Resolver --> Owner[App, owner, kind, version and provenance]
    Owner --> Map[Exact source or decoded-to-raw span]
    Map --> Current{Current and authorized?}
    Current -->|No| Discard[Withhold stale result]
    Current -->|Yes| Native[Native UTF-16 result projection]
    Native -->|Explicit completion| Insert[Selected buffer span only]
    Native -->|Definition / references| Navigate[Read-only proven locations]
    Native -->|Neutral source facts| Lens[Existing CodeLens bench execute and effective execution chain owners]
```

```mermaid
sequenceDiagram
    participant E as Native editor
    participant C as Editor semantic projections/Report_and_translation_catalogue projection
    participant S as Shared facts and lookup
    participant M as Source mapping
    E->>C: Request at captured source position
    C->>S: Resolve role, owner and version
    S-->>C: Facts, provenance, coverage, dependencies
    C->>M: Map exact raw / decoded boundaries
    M-->>C: Native UTF-16 range or unknown
    alt Current authorized result
        C-->>E: Bounded candidates or navigation locations
    else Stale, canceled or unproven
        C-->>E: Withhold invalid projection
    end
    Note over E,C: Display is not authority to execute or write other files
```

## Editor feature behavior

### Qualified DocType completion

The editor provider uses the captured registry, shared source authorization, parser facts and semantic lookup service. Report and translation suggestions use the same route.

Do not add a second resolver. Match exact qualified argument/receiver role before search, not arbitrary quoted literals. Reuse indexed candidate search, canonical spelling and existing ordinary 10 / Single 20 completion caps and incompleteness behavior; retain qualified scope and app provenance; no guessed winner for ambiguous identity. Insert only exact literal content or grammar-appropriate quoted form with quote-safe `TextEdit` ranges; no duplicate quotes.

Support `FR-DT-001` / `FR-DT-002` parity across Python dict-doc calls (`allows_dict_doc`, including nested child-table rows and unclosed keys), 4-tuple filter DocType slots, and JavaScript `object_prop` / `doctype_from_dict_prop` / `FILTERS` / `CHILD_ROW_DICT` / unquoted object key contexts (via Tree-sitter JS without regex fallbacks).

Reject stale/cancelled generation; do not infer completeness from partial indexing. Independently established roles only.


### Owner-aware field completion, hover and inlays

Use shared effective schema and exact semantic role facts, not new index; parent and row separate; standard fields from existing registry with child variants; exclude layout for value roles, preserve 30 existing bounded field completion behavior and incomplete flag. Filter Table/Table MultiSelect roles separately. Parent/child query and cdt/cdn binding, add_fetch link/source/target and trigger/call dispatch require exact versioned signature and lexical facts; no arbitrary receiver, default-as-live inference or unsupported forwarding.

Dynamic Link follows proven same-scope selector; unknown/conditional remains unknown. Hover exposes type/label/options/required and source provenance (effective + base as available), permission only if qualified; inferred type hints configurable, native outline delegates existing symbol owners; no duplicate generic provider. Capture overlay and reject stale responses; never write from hover.


### Reversible embedded-source editor projection

Recognize exact verified field/property contexts in the shared JSON and embedded-script parser; reuse strict JSON structure, single embedded JS parser and reversible decoded-to-raw mapping. Plain dependencies and fetch_from path are distinct; linked segment resolves only proven Link owner. Link-filter encoded JSON support is the editor-only extension; validate context, nested shape/operator and owner before offering candidates; do not run eval or expand diagnostics.

Compose inner/outer mappings, exclude synthetic text, reject malformed escapes and unpaired surrogates, keep unrelated escapes unchanged. If recovery cannot prove context or range, no edit; unknown/partial explicit. JSON autocomplete does not change diagnostic coverage for embedded expressions, DocType fields or translations.


### Method availability (`F021`)

Method completion, argument roles and keyword suggestions are driven directly by the versioned API & hooks registry (`python/frappe_engine/registry/`, `F083`), which serves as the single authoritative method inventory across Python, Document (`doc.*`) and JavaScript APIs. Unsupported or unknown forwarding remains explicitly unknown.

### Semantic highlighting (`F081`)

`python/frappe_engine/semantic_tokens.py` (`C12`) emits verified semantic tokens (`frappeDocType`, `frappeField`, `frappeEndpoint`, `frappeHook` + modifiers `frappeCustom`, `frappeWhitelisted`, `frappeGuest`) via `frappe/semanticTokens`. On the host (`C25`), `typescript/src/semantic/semanticTokensProvider.ts` layers tokens safely over Pylance/JS respecting `frappe-vscode.semanticHighlighting.enabled` and `frappe-vscode.semanticHighlighting.mode` (`auto` | `frappeOnly` | `off`), yielding to full-only upstream providers in `auto` mode so upstream highlighting is never lost.

### Hover, signature help, inlay hints and outline (`F082`)

Owned cleanly in `C12` (`editor_service.py` and `signature_help.py`) rather than bundled into field completion (`F019`):
- **Hover:** Effective/base DocType & field metadata, registry signatures, aliases and version notices.
- **Signature help:** Active parsed argument/keyword tracking with nested-call isolation via `VersionedRegistry`.
- **Inlay hints:** Configurable inferred DocType/field hints for bound document variables (controlled by `frappe-vscode.inlayHints.enabled`, `window` scope, default `true`).
- **Outline:** Structured symbols for DocType JSON sections/fields and `patches.txt` phases/entries.

### Static SQL preview (`F068`)

Owned strictly by Editor Intelligence (`C12` / `C07`, `python/frappe_engine/sql_preview.py`) via read-only `frappe/sqlPreview` — **never** routed through Live-Site Bridge (`C15`) or Live-Site Workbench (`C23`). Compiles qualified literal `frappe.get_all` and `frappe.qb` AST expressions statically into dialect-quoted SQL + redacted bound parameters, returning explicit `unsupported` for dynamic expressions or unknown dialects.

### Role-qualified dotted-path completion

Use the shared SQLite module/symbol queries and hook cursor facts; do not build a resident Python tree. Only recognized path slots permit Frappe completion; use exact kind constraints (module/package traversal, eligible callable or class leaf), no arbitrary quoted-string matches.

Keep existing 40-entry completion boundary/incomplete behavior, exact prefix and UTF-16 replacement span; do not insert extra quotes. Resolve re-exports/relative imports through shared lexical/index evidence only; cycle, unresolved import, ambiguous root or unsupported role is unknown.

Keep static definition and runtime availability distinct. Hover on an independently proven target may expose indexed signature, docstring, kind and app; no arbitrary import/evaluation, permission or endpoint eligibility inference.


### Patch grammar-aware completion and outline

Use the shared `PatchDocument` grammar and exact occurrence spans, not a new INI parser. Register only actual authorized app patches.txt context; existing language selector change belongs editor intelligence, not diagnostics path scope. In a header context suggest legal phase names with exact bracket-aware insertion; do not auto-convert legacy plain files or repair mixed/invalid grammar.

Offer indexed modules appropriate for patch registration only in a proven module-token location; if execute binding is unknown label uncertainty rather than infer runnable.

Preserve case, CRLF, BOM, raw whitespace and suffix identity; no completion in comment, inline execute payload, unsupported finally: or arbitrary plaintext. Outline projects actual sections and entry occurrences (implicit legacy phase labeled, not fabricated header).

No writes except native user-selected completion in captured buffer; patch creation remains Patch Creation.


### Patch registration-to-source navigation

Use the patch parser’s `execution_key`, `module_identity`, `phase_state` and typed target lookup; navigate module-token span to proven effective module-level execute binding, not a nested same-named method or invented file path. Proven callable alias may expose registration binding and origin as separate locations; no unsupported alias inference. Distinct suffix keys share source target without losing registration identity.

Reverse navigation retains each occurrence, including exact dotted inline recognition as a source hint only, never implied .execute() call. Inline and deferred/unsupported entries show exact source/uncertainty, no synthesized execute target. Static preview may show phase, registration and rerun implications; actual history or migrate stays explicit Maintenance & Build, no execution or inferred history.


### Hook registration and target navigation

Use shared hook facts, version compatibility and indexed resolution; recognize proven hook key/value role, including supported static list/tuple/wildcard and app provenance. Navigate exact registration and target, distinguish callable, controller class and assets when role requires each; source declarations are not runtime effective order.

Keep distinct contributions and report ambiguity; dynamic, unsupported or opaque hook values remain unknown. Use qualified alias/relative-import resolution only and no fallback import. Reverse registration set is shared with DocType References and Effective Execution Chain (CodeLens & Side Panel); the `bench execute` CodeLens projection consumes facts only.

No execution, permission or effective ACL inference.


### Endpoint navigation, signature and eligibility separation

Use the captured registry and index to identify `frappe.call` string/object, `xcall` and verified controller-call roles; identify source callable independently of invocation eligibility. Show original and override contributors with exact provenance; effective override only under qualified order; unknown Server Script/forwarding remains unknown. Whitelist, guest and supported verbs are separate source/qualified metadata (not effective permissions); a non-whitelisted proven source definition remains inspectable.

Signature help for registered calls uses existing native signature-help payload, exact UTF-16 label ranges, active argument/keyword/overload from parsed facts, version notes and nested call isolation. Endpoint contract preview uses proven indexed declaration/forwarding, not a guessed positional binding from args object; unknown kwargs/overload => no fabricated active binding. Test both the qualified and rejected signature-help cases; method completion remains restricted to the independently qualified inventory. Hover shows signature/provenance with unknown eligibility explicit.

Authorized endpoint HTTP request workbench owns explicit invocation, CodeLens `bench execute` owns lenses and delegated actions; no call, debug, credentials or live acquisition from editor navigation.


### Exact bidirectional source reference graph

Use existing semantic fact and index ownership; resolve exact DocType/field identity by app, owner/parent/row and proven syntactic role. Index/query exact occurrences with source provenance, raw/decoded range and captured source revision; normalize only according to qualified grammar, no regex hit as proof. Definition chooses schema/field declaration or controller by role (never fabricated controller); expose alternatives where genuinely ambiguous.

Bidirectional Find All References/Peek uses same proven relation set, explicit incomplete coverage and separate uncertain candidates. Endpoint/hook/patch relation uses respective owning resolver. Report JS filter↔backend use delegated to Report source explorer and coding assistance; template facts to the Jinja context and document-field services, including nested child-table loops. Generated type links via TypeScript Interface Generator. Native editor UTF-16 map, Unicode and overlay currentness.

No live fetch, source write or arbitrary string matching. Merged Effective Schema View read-only inspector consumes same projection; CodeLens under `codelens_service.py` consumes indexed SQLite `references_and_relations` (`py_call`, `js_call`, `schema_ref`, `custom_ref`, `report_ref` via `idx_refs_target`, overlay-masked, excluding hooks) and emits `Frappe Hooks (<DocType>)` plus separate inline clickable category lenses (or `Usages (<DocType>): 0`) on `.py` controllers, DocType `.json` schemas, and `.js`/`.jsx` `frappe.ui.form.on` registrations, reusing `frappe-vscode.peekHookLocations`.


### Read-only rename-impact preview

Capture one proven field or DocType identity and proposed name; reuse DocType References semantic references and TypeScript Interface Generator generated-block/report/template contributors. Partition exact known usages, possible/unknown dynamic usages, generated artifacts and migration consequences; include provenance and source revisions. Same-named field on different owner excluded; escaped tokens require reversible raw span; unknown SQL/alias/override never promoted by text search. Preview is nonmutating and never a blind rename or live schema migration.

Stale or unauthorized candidate invalidates applicable evidence/preview; no automatic workspace edit, no new rename authority. Optional future edit must use separately qualified existing guarded scope (not authorized here); retain existing quick-action architecture/LSP and MCP integration contracts restrictions and native Desk schema administration boundary.


### Version-qualified source translation catalogue

Use shared Report and translation catalogue editor catalogue projection (`frappe-vscode.lookupTranslations` via `frappe/translations/lookup`) and source facts, exact decoded source key/context, language/app and raw CSV cell span. Read quoted 2/3-column entries, newline decoding and context collision semantics; keep raw provenance, duplicate/inherited candidates and ambiguity rather than guess effective translations. Missing/stale review only when qualified extraction and relevant catalogue coverage complete; incomplete/unsupported/Babel uncertainty explicit.

Diff proposed text in source file context, preserve exact placeholder identities/multiplicity and verified format semantics (including legal reorder only if proven); no silent overwrite, plural inference or universal extractor claim.

Preserve source compatibility-46 static split JS info (not extraction failure), never combine independent translator calls; source compatibility-47 raw vs translated label/context distinction and withheld action. Native editor opens verified source location or guarded existing edit; extraction/export requires explicit qualified workflow, no runtime translation mutation or Desk editor duplication.

No new diagnostic or action provider.


## Shared source query boundary

Use the same authorized SQLite semantic query ports and captured active-source overlays as other consumers (including static read-only preview commands `frappe-vscode.previewStaticSql` and `frappe-vscode.previewRenameImpact`). Do not construct a full workspace index or a per-feature database; preserve existing exact roles, ordering, spans, completeness, permissions and feature-specific limits. Query and UI results are request-local or bounded to actual active ownership. See [source index](source-index.md#sqlite-backed-semantic-index-and-query-lifecycle).

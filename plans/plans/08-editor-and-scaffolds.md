# Plan 08 — Editor intelligence, navigation and scaffolding

**Storage invariant:** Use the SQLite-backed capture/query design in Plan 03 after WP-04-A; no resident workspace mirror or legacy fallback.


<!-- task I-F018 -->

## 39 — I-F018: DocType Autocomplete

Prerequisite: I-F075. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 25 |


### SIDX-01 — index consumer constraint

Exact role-qualified names via selected normalized DocType query with original ranking and caps. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F018 — DocType Autocomplete**

Existing status: COMPLETED. Existing source evidence: python/lsp_server.py: _compute_completion dispatches Python ROUTER and JS form/db contexts; python/frappe_engine/bench_graph.py: search_doctypes.

Gap to close (verify actual checkout): Registry-supported Python/JS call sites suggest DocTypes, including Single-specific contexts. Full external method-list coverage is separately blocked at F021.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Suggest eligible DocTypes in approved Python and JS contexts, including supported Single contexts.

Negative/edge cases: Non-DocType strings; ambiguous app; incomplete index; case/Unicode; cancellation and stale capture.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use existing C12/C26 provider route from captured registry, C04/C06/C07 context and facts, no second resolver. Match exact qualified argument/receiver role before search, not arbitrary quoted literals. Reuse indexed candidate search, canonical spelling and existing ordinary 10 / Single 20 completion caps and incompleteness behavior from E27; retain qualified scope and app provenance; no guessed winner for ambiguous identity. Insert only exact literal content or grammar-appropriate quoted form; no duplicate quotes. Reject stale/cancelled generation; do not infer completeness from partial indexing. Independently established roles only; F021 remains blocked.

Owner: C12; collaborators: C04 C06 C07 C25; budget references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Evidence: E01 E03 E05 E10 E12 E24 E27 E28 E33 E34 E45 T07 T08; P07-A; RF-P04 B03–B05/B29.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Qualified DocType completion. No new effect authority.

### Common feature-group implementation constraints

#### Existing shared constraints (references, not replacement specifications)

RF-P02 testing-policy.md and DOC-01; RF-P03 feature-architecture-crosswalk.csv, C12/C26 and existing collaborators; RF-P04 shared-services-and-performance.md, B02–B05, B21/B29/B30 as applicable; P04-A/B/C, P07-A, P19/P20 and CRC retention/currentness. These existing authorities control. Native LSP positions are UTF-16; shared spans are source-exact code-point boundaries. Cancellation, authorization and publication precede result exposure; no new persistence writer. Read-only projection must use existing authorized acquisition. No generic fallback scan of arbitrary strings. Candidate spans are not edit authority. Use existing document and registry generation, request-local captures, negative dependency observation and bounded admission. Existing P19/P20 validation admission and partial result publication are unchanged. Original F021 missing inventory is not reconstructed.


#### Gap-only contracts


#### Acceptance use

`verification-ledger.csv` is the single active register, with the exact 6,506 approved rows retained and new ROUND_A_CONTRACT / ROUND_A_SCENARIO rows marked candidate. Each scenario links directly to one or more original acceptance IDs; sharing a concrete fixture across categories does not create duplicate test identity. `fixture-RA01.json` defines exact synthetic metadata, marker/range convention, before/after states and common no-effect oracles. For a test with alternative subinputs, run each independently (stable suffix `/01`, `/02`, etc. in listed order); the parent scenario is not an executed count. The frozen ERPNext snippets and existing tests are referenced by the unchanged preliminary evidence IDs; this is not new source inspection. Concrete cases are specifications, not executable tests. Where installed capability, precise encoded filter shape, parser recovery or version qualification is required, the case stays conditional; no feature delivery claim. Actual qualification uses pinned P22 and RF-P04 workloads and existing numeric ceilings. Cross-owner hooks, patch outline, generated types and rename remain later Round A subsets. Signature help remains later RF-P06 subset; editor-side CodeLens projection interfaces remain coordinated with F008/F062 owners (RF-P08), with no reassignment of execution authority. No new feature/path/threshold.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F018 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F018 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F018 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F018 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F018 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F018 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F018 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F018` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F019 -->

## 40 — I-F019: Field Autocomplete

Prerequisite: I-F018. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 45 |


### SIDX-01 — index consumer constraint

Selected effective schema/field/child query and exact customizations/overrides, no full EditorSchemas; existing 30-cap and source ranges. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F019 — Field Autocomplete**

Existing status: COMPLETED. Existing source evidence: python/lsp_server.py: _field_completion_items, _compute_completion; python/frappe_engine/schema_merger.py: get_effective_doctype; Python ROUTER and JS field contexts.

Gap to close (verify actual checkout): Effective fields, standard fields and child-table paths supported; exact API inventory independently assessed.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Resolve effective schema, standard fields and child paths, with completion context-specific filtering. Additive r0.1.1 requirements: RF-P02-C026: Field-aware hover includes type/label/options/required and source provenance, permission context only if qualified; inferred DocType and child-row inlay hints; document outline for fields, events, hooks, patch sections via F036/F038; configurable density and no generic provider duplication. RF-P02-C027: Follow sibling selector only when known, preserve conditional/unknown; resolve parent/child cdt/cdn, three-argument query roles, add_fetch, frm.trigger/call and field owner using qualified facts. No F021 completion inference.

Negative/edge cases: Unknown receiver; Dynamic Link; field removed by overlay; same name on parent/child; incomplete metadata. Additional explicit edge/negative acceptance: RF-P02-C026: Unknown receiver, stale metadata, dynamic target, disabled hints or unavailable permission context → Unknown/hidden hints correctly; no false permissions or generic duplicates RF-P02-C027: Unknown selector, ambiguous receiver or unsupported invocation signature → No guessed target or invalid completion; F021 blocker retained

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use shared effective schema and exact semantic role facts, not new index; parent and row separate; standard fields from existing registry with child variants; exclude layout for value roles, preserve 30 existing bounded field completion behavior E02 and incomplete flag. Filter Table/Table MultiSelect roles separately. Parent/child query and cdt/cdn binding, add_fetch link/source/target and trigger/call dispatch require exact versioned signature and lexical facts; no arbitrary receiver, default-as-live inference or unsupported forwarding. Dynamic Link follows proven same-scope selector; unknown/conditional remains unknown. Hover exposes type/label/options/required and source provenance (effective + base as available), permission only if qualified; inferred type hints configurable, native outline delegates existing symbol owners; no duplicate generic provider. Capture overlay and reject stale responses; never write from hover.

Owner: C12; collaborators: C04 C06 C07 C25; budget references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Evidence: E02 E05 E12 E14–E20 E27 E35–E38 E45–E48 T03 T12; P07-A; RF-P02-C026/027.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Owner-aware field completion, hover and inlays. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F019 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F019 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F019 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F019 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F019 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F019 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F019 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F019` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F020 -->

## 41 — I-F020: `eval:` Expression IntelliSense

Prerequisite: I-F019. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 36 |


### SIDX-01 — index consumer constraint

Selected embedded field/context role and reversible source spans; no whole schema. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F020 — `eval:` Expression IntelliSense**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_completion handles Python and JS, not JSON expression cursors; python/frappe_engine/validator.py: _validate_json syntax only; python/frappe_engine/bench_graph.py: find_field_usages recognizes some expression references.

Gap to close (verify actual checkout): No eval: autocomplete or expression/fetch_from validation; existing reference search is not a validator.

Approved scope: Split — expression/fetch validation; completion deferred.

Required result: Complete supported eval and dependency fields with exact source spans; preserve plain field dependency and fetch_from distinction. Additive r0.1.1 requirements: RF-P02-C028: Recognize nested encoded Link filters, reversible string spans, relevant operator/type/owner and fieldname vs eval vs fetch path; restrict approved diagnostic role boundaries; no execution or new predicate.

Negative/edge cases: Malformed JSON escape; incomplete expression; unknown doc; wrong field role; no eval execution. Additional explicit edge/negative acceptance: RF-P02-C028: Malformed escape, ordinary string, unknown operator/field or eval-like text → No execution or fabricated diagnostic; unknown where unsupported

**Implementation contract — apply this exact approved behavior to the existing owners:**

Recognize exact verified field/property contexts in P04-C §3; reuse strict JSON structure, single embedded JS parser and reversible decoded-to-raw mapping. Plain dependencies and fetch_from path are distinct; linked segment resolves only proven Link owner. Link-filter encoded JSON support is the approved editor-only NF-03/C028 extension; validate context, nested shape/operator and owner before offering candidates; do not run eval or expand diagnostics. Compose inner/outer mappings, exclude synthetic text, reject malformed escapes and unpaired surrogates, keep unrelated escapes unchanged. If recovery cannot prove context or range, no edit; unknown/partial explicit. P04-C exclusion of JSON autocomplete is diagnostic implementation scope only; no changes to WP-02/P07/P16.

Owner: C12; collaborators: C04 C06 C07 C25; budget references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Evidence: P04-C §§2–3; P07-A; RF-P02 NF-03/NF-04/C028; E24; original NF-03 preserved research (asset_repair.json and link.js:665–710).


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Reversible embedded-source editor projection. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F020 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F020 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F020 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F020 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F020 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F020` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F034 -->

## 42 — I-F034: Dotted Path Autocomplete

Prerequisite: I-F020. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 24 |


### SIDX-01 — index consumer constraint

Indexed module parent/child and symbol lookup; exact role, order and 40 cap, no Python tree. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F034 — Dotted Path Autocomplete**

Existing status: COMPLETED. Existing source evidence: python/lsp_server.py: _hooks_py_completion_items -> _python_tree_completion_items for python_target; python/frappe_engine/hooks_evaluator.py: extract_hooks_cursor_context; python/frappe_engine/bench_graph.py: complete_python_path.

Gap to close (verify actual checkout): Indexed static paths offered with target-kind constraints; dynamic paths cannot be guaranteed.

Approved scope: Dependency — static path completion/index; preserve UI.

Required result: Complete indexed dotted path with appropriate module/class/function kind.

Negative/edge cases: Alias/relative import; unresolved runtime import; missing module; cancellation.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse the existing indexed Python tree and hook cursor facts. Only recognized path slots permit Frappe completion; use exact kind constraints (module/package traversal, eligible callable or class leaf), no arbitrary quoted-string matches. Keep existing 40-entry completion boundary/incomplete behavior (E03), exact prefix and UTF-16 replacement span; do not insert extra quotes. Resolve re-exports/relative imports through shared lexical/index evidence only; cycle, unresolved import, ambiguous root or unsupported role is unknown. Keep static definition and runtime availability distinct. Hover on an independently proven target may expose indexed signature, docstring, kind and app; no arbitrary import/evaluation, permission or endpoint eligibility inference.

Owner: C12; collaborators: C04 C06 C07 C25; resource references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Existing preliminary evidence: E03 E04 E21 E25 E28 T04. Original requirements and edges: RF-P02 feature register F034. Parent acceptance IDs: RF-P02-F034-UNIT-01; RF-P02-F034-POS-02; RF-P02-F034-NEG-03; RF-P02-F034-EDGE-04; RF-P02-F034-INT-05; RF-P02-F034-SEC-06; RF-P02-F034-UI-07; RF-P02-F034-PERF-08; RF-P02-F034-E2E-09.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Role-qualified dotted-path completion. No new effect authority.

### Common feature-group implementation constraints

#### Shared contracts (reference only)

RF-P02 testing-policy and DOC-01; RF-P03 component and dependency registers; RF-P04 corrected service/resource contracts and W05, W01; P04-C, P08/P09, P11-A with VCP-24, P16 with VCP-46/47, P19/P20/CRC and applicable G01–G17. Shared source capture and exact role/span facts, UTF-16 native positions, currentness/cancellation, resource and trust admission, no new index or persistence writer. Source navigation is read-only. C12/C26 and existing collaborators own these projections; no new component or file allocation. A01 remains unchanged.


#### Missing feature-specific contracts


#### Cross-owner handoff (no ownership changes)

F008/F062 (RF-P08): A02 returns verified locations, kind, signature, provenance, captured generation and uncertainty; F008 applies C022–024 lens matrix, configurable density, lazy resolution and existing effect authorization. F062 owns hook/workflow source inspection; do not create new lenses, execute/debug or scheduler actions in A02. F006 owns site-qualified patch history/migrate; F005 patch creation remains RF-P07; F042–44 Jinja context RF-P09; F073 generated type comparison/TS output RF-P07; F077 report relation and F080 endpoint workbench keep their approved owning phases. A02 integration cases requiring these later providers remain conditional until those contracts are available; no owner reassignment or missing feature claim.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F034 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F034 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F034 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F034 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F034 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F034 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F034 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F034` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F036 -->

## 43 — I-F036: Section & Dotted Path Autocomplete

Prerequisite: I-F034. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 27 |


### SIDX-01 — index consumer constraint

Ordered patch entry and module lookup; no raw all-patches cache. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F036 — Section & Dotted Path Autocomplete**

Existing status: PENDING. Existing source evidence: python/frappe_engine/bench_graph.py: parse_patches_txt returns a set; python/lsp_server.py: _compute_completion dispatches Python/JS; typescript/src/common/utilities.ts: getDocumentSelector excludes patches.txt plaintext.

Gap to close (verify actual checkout): No section-aware completion or patch path completion; scaffold helper section editing is not autocomplete.

Approved scope: Split — patch parser; completion deferred.

Required result: Complete patch section and eligible dotted path in correct grammar location.

Negative/edge cases: Legacy unsectioned file; inline execute; suffixed module; comments and incomplete token.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use approved P04-C/P11-A PatchDocument and exact occurrence spans, not a new INI parser. Register only actual authorized app patches.txt context; existing language selector change belongs RF-P06, not diagnostics path scope. In a header context suggest legal phase names with exact bracket-aware insertion; do not auto-convert legacy plain files or repair mixed/invalid grammar. Offer indexed modules appropriate for patch registration only in a proven module-token location; if execute binding is unknown label uncertainty rather than infer runnable. Preserve case, CRLF, BOM, raw whitespace and suffix identity; no completion in comment, inline execute payload, unsupported finally: or arbitrary plaintext. Outline projects actual sections and entry occurrences (implicit legacy phase labeled, not fabricated header). No writes except native user-selected completion in captured buffer; patch creation remains F005.

Owner: C12; collaborators: C04 C06 C07 C25; resource references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Existing preliminary evidence: E03 E40 E41 T04. Original requirements and edges: RF-P02 feature register F036. Parent acceptance IDs: RF-P02-F036-UNIT-01; RF-P02-F036-POS-02; RF-P02-F036-NEG-03; RF-P02-F036-EDGE-04; RF-P02-F036-INT-05; RF-P02-F036-SEC-06; RF-P02-F036-UI-07; RF-P02-F036-PERF-08; RF-P02-F036-E2E-09.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Patch grammar-aware completion and outline. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F036 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F036 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F036 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F036 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F036 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F036` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F038 -->

## 44 — I-F038: Patches (`patches.txt`)

Prerequisite: I-F036. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 25 |


### SIDX-01 — index consumer constraint

Exact patch execution/module identity query, ordered source spans, no full tree. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F038 — Patches (`patches.txt`)**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_definition extracts quoted tokens; typescript/src/common/utilities.ts: getDocumentSelector excludes plaintext patches.txt.

Gap to close (verify actual checkout): No unquoted patch-entry navigation or execute target selection.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Navigate patch registration to actual module execute definition.

Negative/edge cases: Inline execute; suffix/comments; missing module; unresolved target; authorized path.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use P11-A exact execution_key, module_identity, phase_state and typed target lookup; navigate module-token span to proven effective module-level execute binding, not a nested same-named method or invented file path. Proven callable alias may expose registration binding and origin as separate locations; no unsupported alias inference. Distinct suffix keys share source target without losing registration identity. Reverse navigation retains each occurrence, including P11-A exact dotted inline recognition as a source hint only, never implied .execute() call. Inline and deferred/unsupported entries show exact source/uncertainty, no synthesized execute target. Static preview may show phase, registration and rerun implications; actual history or migrate stays explicit F006, no execution or inferred history.

Owner: C12; collaborators: C04 C06 C07 C25; resource references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Existing preliminary evidence: E08 E21 E40 E41 E23. Original requirements and edges: RF-P02 feature register F038. Parent acceptance IDs: RF-P02-F038-UNIT-01; RF-P02-F038-POS-02; RF-P02-F038-NEG-03; RF-P02-F038-EDGE-04; RF-P02-F038-INT-05; RF-P02-F038-SEC-06; RF-P02-F038-UI-07; RF-P02-F038-PERF-08; RF-P02-F038-E2E-09; RF-P02-NF-09-AC-01.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Patch registration-to-source navigation. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F038 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F038 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F038 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F038 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F038 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F038` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F039 -->

## 45 — I-F039: Hooks (`hooks.py`)

Prerequisite: I-F038. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 24 |


### SIDX-01 — index consumer constraint

Relevant hook/target lookup and indexed reverse wrappers; same provenance and version. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F039 — Hooks (`hooks.py`)**

Existing status: COMPLETED. Existing source evidence: python/lsp_server.py: _compute_definition resolves quoted dotted symbols via DEP_INSPECTOR.resolve_indexed and returns indexed file/line; hooks assets and traced hook names have separate branches.

Gap to close (verify actual checkout): Static quoted paths supported; dynamic expressions not resolved.

Approved scope: Preserve navigation; shared resolver.

Required result: Navigate known hook target to exact source definition.

Negative/edge cases: Dynamic/aliased path; wrong kind; ambiguous app; out-of-root symlink.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use P08 and approved VCP hook facts and shared indexed resolution; recognize proven hook key/value role, including supported static list/tuple/wildcard and app provenance. Navigate exact registration and target, distinguish callable, controller class and assets when role requires each; source declarations are not runtime effective order. Keep distinct contributions and report ambiguity; dynamic, unsupported or opaque hook values remain unknown. Use qualified alias/relative-import resolution only and no fallback import. Reverse registration set is shared with F041 and F062; F008 CodeLens lazy projection consumes facts only. No execution, permission or effective ACL inference.

Owner: C12; collaborators: C04 C06 C07 C25; resource references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Existing preliminary evidence: E04 E08 E21 E25 T04. Original requirements and edges: RF-P02 feature register F039. Parent acceptance IDs: RF-P02-F039-UNIT-01; RF-P02-F039-POS-02; RF-P02-F039-NEG-03; RF-P02-F039-EDGE-04; RF-P02-F039-INT-05; RF-P02-F039-SEC-06; RF-P02-F039-UI-07; RF-P02-F039-PERF-08; RF-P02-F039-E2E-09.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Hook registration and target navigation. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F039 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F039 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F039 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F039 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F039 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F039 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F039 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F039` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F040 -->

## 46 — I-F040: Whitelisted Methods in JS

Prerequisite: I-F039. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 29 |


### SIDX-01 — index consumer constraint

Selected endpoint/symbol/forwarding/whitelist queries and exact related source; no endpoint mirror. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F040 — Whitelisted Methods in JS**

Existing status: COMPLETED. Existing source evidence: python/lsp_server.py: _compute_definition resolves quoted dotted paths and _resolve_controller_method_for_js resolves local controller calls.

Gap to close (verify actual checkout): Navigation uses general indexed resolution rather than gating all targets by whitelist; non-whitelisted targets can also be inspected. Separate diagnostics check eligibility.

Approved scope: Preserve navigation; shared resolver.

Required result: Navigate JS dotted call and controller call to resolved Python definition, distinguish eligibility from navigation.

Negative/edge cases: Overridden endpoint; non-whitelisted definition; dynamic method; stale index; unauthorized path.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse captured registry and index: prove frappe.call string/object, xcall and qualified controller-call roles; identify source callable independently of invocation eligibility. Show original and override contributors with exact provenance; effective override only under qualified order; unknown Server Script/forwarding remains unknown. Whitelist, guest and supported verbs are separate source/qualified metadata (not effective permissions); a non-whitelisted proven source definition remains inspectable. Signature help for registered calls uses existing E06/E16 native payload, exact UTF-16 label ranges, active argument/keyword/overload from parsed facts, version notes and nested call isolation. Endpoint contract preview uses proven indexed declaration/forwarding, not a guessed positional binding from args object; unknown kwargs/overload => no fabricated active binding. Preserve T05/T06 cases, no F021 inventory completion. Hover shows signature/provenance with unknown eligibility explicit. F080 owns explicit invocation, F008 owns lenses and delegated actions; no call, debug, credentials or live acquisition from editor navigation.

Owner: C12; collaborators: C04 C06 C07 C25; resource references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Existing preliminary evidence: E06 E08 E16 E17 E21 E39 T05 T06 E36 E37 E38. Original requirements and edges: RF-P02 feature register F040. Parent acceptance IDs: RF-P02-F040-UNIT-01; RF-P02-F040-POS-02; RF-P02-F040-NEG-03; RF-P02-F040-EDGE-04; RF-P02-F040-INT-05; RF-P02-F040-SEC-06; RF-P02-F040-UI-07; RF-P02-F040-PERF-08; RF-P02-F040-E2E-09; RF-P02-NF-08-AC-01.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Endpoint navigation, signature and eligibility separation. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F040 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F040 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F040 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F040 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F040 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F040 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F040 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F040` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F041 -->

## 47 — I-F041: DocType References

Prerequisite: I-F040. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 30 |


### SIDX-01 — index consumer constraint

Indexed typed reference and reverse dependency query with sound B27 fallback; complete native results not silently capped. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F041 — DocType References**

Existing status: COMPLETED. Existing source evidence: python/lsp_server.py: _compute_definition resolves quoted DocType name to controller Python file if indexed, otherwise JSON; applies to Python, JS and hooks.py.

Gap to close (verify actual checkout): Static line-local quoted token only; no claim for dynamic references.

Approved scope: Preserve navigation; shared schema.

Required result: Navigate verified DocType role to controller or schema as intended. Additive r0.1.1 requirements: RF-P02-C025: Support verified JSON DocType/field ↔ Python/JS/template references and Peek/Find All References, JS endpoint ↔ Python definition/callers, hook and patch registrations ↔ targets, and report JS filter ↔ backend use via F077. Exact source ranges and uncertainty, no unrelated-string match.

Negative/edge cases: Ordinary string; custom-only DocType; duplicated names; unavailable controller. Additional explicit edge/negative acceptance: RF-P02-C025: Unrelated literal, ambiguous override, missing controller, dynamic reference, Unicode offset → No invented reference; ambiguity and UTF-16 mapping correct

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use existing semantic fact and index ownership; resolve exact DocType/field identity by app, owner/parent/row and proven syntactic role. Index/query exact occurrences with source provenance, raw/decoded range and captured source revision; normalize only according to qualified grammar, no regex hit as proof. Definition chooses schema/field declaration or controller by role (never fabricated controller); expose alternatives where genuinely ambiguous. Bidirectional Find All References/Peek uses same proven relation set, explicit incomplete coverage and separate uncertain candidates. Endpoint/hook/patch relation uses respective owning resolver. Report JS filter↔backend use delegated to F077; template facts to F042–44. Generated type links via F073. Native editor UTF-16 map, Unicode and overlay currentness. No live fetch, source write or arbitrary string matching. F063 read-only inspector consumes same projection; CodeLens under F008/F062 receives neutral facts lazily.

Owner: C12; collaborators: C04 C06 C07 C25; resource references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Existing preliminary evidence: E08 E12 E14 E15 E21 E22 E23 E44 E45 E47 E48 E49 E50 E51. Original requirements and edges: RF-P02 feature register F041. Parent acceptance IDs: RF-P02-F041-UNIT-01; RF-P02-F041-POS-02; RF-P02-F041-NEG-03; RF-P02-F041-EDGE-04; RF-P02-F041-INT-05; RF-P02-F041-SEC-06; RF-P02-F041-UI-07; RF-P02-F041-PERF-08; RF-P02-F041-E2E-09; RF-P02-PX-08-AC-01; RF-P02-C025-A; RF-P02-C025-B.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Exact bidirectional source reference graph. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F041 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F041 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F041 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F041 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F041 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F041 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F041 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F041` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F076 -->

## 48 — I-F076: Safe source rename-impact preview

Prerequisite: I-F041. Components: C12 C04 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 23 |
| `typescript/test/editorNavigation.test.ts` | 5 |


### SIDX-01 — index consumer constraint

Same proven identity/reference query, read-only impact with exact coverage; no full-workspace impact graph. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F076 — Safe source rename-impact preview**

Existing status: NOT PRESENT AS DISTINCT APPROVED FEATURE. Existing source evidence: Frappe custom/doctype/custom_field/custom_field.py:384–431; W09

Gap to close (verify actual checkout): Read-only refactoring impact analysis across known references and unknowns is distinct from individual navigation/completion and from native Desk schema rename.

Approved scope: No prior separate feature identity; candidate only.

Required result: Preview renaming a field in one DocType; return exact Python/JS/JSON/template references and generated-type impact with source provenance. Additive r0.1.1 requirements: RF-P02-C030: Preview exact field/DocType source usages including report filters, hook paths, templates and generated type impact; label unknown runtime references/migration consequence; no blind rename or live schema mutation; any workspace edit requires qualified existing scope.

Negative/edge cases: Same field in unrelated DocType, escaped strings, unresolved dynamic SQL, stale file revision, unauthorized root; no actual file or DB change. Additional explicit edge/negative acceptance: RF-P02-C030: Dynamic reference, ambiguous symbol or stale buffer → Unknown explicit; no blind replace or migration

**Implementation contract — apply this exact approved behavior to the existing owners:**

Capture one proven field or DocType identity and proposed name; reuse F041 semantic references and F073 generated-block/report/template contributors. Partition exact known usages, possible/unknown dynamic usages, generated artifacts and migration consequences; include provenance and source revisions. Same-named field on different owner excluded; escaped tokens require reversible raw span; unknown SQL/alias/override never promoted by text search. Preview is nonmutating and never a blind rename or live schema migration. Stale or unauthorized candidate invalidates applicable evidence/preview; no automatic workspace edit, no new rename authority. Optional future edit must use separately qualified existing guarded scope (not authorized here); retain existing P17/P20 restrictions and native Desk schema administration boundary.

Owner: C12; collaborators: C04 C06 C07 C25; resource references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Existing preliminary evidence: E21 E22 E44 E47 E48 E49 E50 E51. Original requirements and edges: RF-P02 feature register F076. Parent acceptance IDs: RF-P02-F076-UNIT-01; RF-P02-F076-POS-02; RF-P02-F076-NEG-03; RF-P02-F076-EDGE-04; RF-P02-F076-INT-05; RF-P02-F076-SEC-06; RF-P02-F076-UI-07; RF-P02-F076-PERF-08; RF-P02-F076-E2E-09; RF-P02-F076-FIXTURE-10; RF-P02-PX-10-AC-01; RF-P02-C030-A; RF-P02-C030-B.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Read-only rename-impact preview. No new effect authority.

### UI layout and interaction implementation — Read-only rename-impact preview

Native source-context command: show exact qualified old identity and proposed new name, proven occurrences grouped by owner/path with exact spans, ambiguous or unsupported references separately, and captured revision/coverage. Selecting an occurrence navigates to source only. No Apply/Rename-all action, file writes or site mutations. Reject stale or unauthorized navigation; refresh explicitly. Native editor rename is not implied.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F076 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F076 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F076 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/queries.py | conditional CREATE or reuse existing owner | C07 | F076 only: single C07 read-only semantic query/projection for this feature; no new parser or index. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_semantic_queries.py | conditional CREATE or reuse existing owner | VERIFY | F076 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/editorNavigation.test.ts | conditional CREATE or reuse existing owner | VERIFY | F076 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/common/vscodeapi.ts | scoped MODIFY / retain if already sufficient | C25 | F076 only: exact host editor mapping/navigation; no new source authority. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F076 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F076 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F076` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F079 -->

## 49 — I-F079: Source translation catalogue tooling

Prerequisite: I-F076. Components: C26 C06 C07 C12 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_editor_projections.py` | 36 |


### SIDX-01 — index consumer constraint

Version-qualified source translation queries and bounded authorized scan, no whole catalogue retention. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F079 — Source translation catalogue tooling**

Existing status: NOT PRESENT AS DISTINCT APPROVED FEATURE. Existing source evidence: Frappe translate.py:174–222; commands/translate.py:51–86; approved VCP-46/47

Gap to close (verify actual checkout): Source-to-versioned-catalogue navigation, extraction review and file diffs are distinct developer workflows; no duplicate Translation DocType editor or expanded diagnostics.

Approved scope: No prior separate feature identity; candidate only.

Required result: Locate a verified source literal and matching CSV key/context; show placeholder-preserving source file diff; open native editor for explicit file edits. Additive r0.1.1 requirements: RF-P02-C039: Locate source string and CSV context/placeholder, review missing/stale candidates only with qualified extraction; version-aware extraction/export and guarded source edit via native editor; preserve VCP-46/47 uncertainty.

Negative/edge cases: CSV quotes, Unicode, context collisions, plural/placeholder differences, incomplete extractor, missing language/catalog, stale range; do not claim missing translation with incomplete extraction. Additional explicit edge/negative acceptance: RF-P02-C039: Unqualified extractor, conflicting context, stale file → No false missing translation or automatic overwrite; no Desk editor

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use shared C26 editor catalogue projection and source facts, exact decoded source key/context, language/app and raw CSV cell span. Read quoted 2/3-column entries, newline decoding and context collision semantics from E42/E43; keep raw provenance, duplicate/inherited candidates and ambiguity rather than guess effective translations. Missing/stale review only when qualified extraction and relevant catalogue coverage complete; incomplete/unsupported/Babel uncertainty explicit. Diff proposed text in source file context, preserve exact placeholder identities/multiplicity and verified format semantics (including legal reorder only if proven); no silent overwrite, plural inference or universal extractor claim. Preserve VCP-46 static split JS info (not extraction failure), never combine independent translator calls; VCP-47 raw vs translated label/context distinction and withheld action. Native editor opens verified source location or guarded existing edit; extraction/export requires explicit qualified workflow, no runtime translation mutation or Desk editor duplication. No new diagnostic or action provider.

Owner: C26; collaborators: C06 C07 C12 C25; resource references: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29;  Existing preliminary evidence: E17 E42 E43. Original requirements and edges: RF-P02 feature register F079. Parent acceptance IDs: RF-P02-F079-UNIT-01; RF-P02-F079-POS-02; RF-P02-F079-NEG-03; RF-P02-F079-EDGE-04; RF-P02-F079-INT-05; RF-P02-F079-SEC-06; RF-P02-F079-UI-07; RF-P02-F079-PERF-08; RF-P02-F079-E2E-09; RF-P02-F079-FIXTURE-10; RF-P02-PX-26-AC-01; RF-P02-C039-A; RF-P02-C039-B.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/editor-intelligence.md; developer-docs/editor-intelligence.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Version-qualified source translation catalogue. No new effect authority.

### UI layout and interaction implementation — Translation catalogue projection

Use the existing source projection and native-first search: source key/context/language, exact decoded source value, qualified format, provenance and observed coverage. Distinguish absent/unknown/ambiguous/invalid from a proven entry. Review any separately admitted catalogue operation using exact target and revision; no translation portal, arbitrary catalogue rewrite or external service. Keep source navigation and proof-qualified operations distinct.

Verify this presentation through the existing assigned acceptance cases below; their exact IDs, scope and oracle remain controlling.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/source_catalogs.py | conditional CREATE or reuse existing owner | C26 | F079 only: C26 source-only report/translation catalogue for this feature. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_source_catalogs.py | conditional CREATE or reuse existing owner | VERIFY | F079 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F079 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/lsp_server.py | scoped MODIFY / retain if already sufficient | C03 | F079 only: exact existing editor registration/routing and transport mapping only; no diagnostic lifecycle changes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_editor_projections.py | conditional CREATE or reuse existing owner | VERIFY | F079 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only exact feature command/view/language contribution if needed; no dependency/engine/diagnostic changes. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F079 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F079 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F079` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F042 -->

## 50 — I-F042: Frappe Context Suggestions

Prerequisite: I-F079. Components: C13 C12 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Native editor entry point

`typescript/src/common/utilities.ts::getDocumentSelector()` currently registers Python, JS/JSX and JSON only; `common/server.ts` passes that selector to the actual language client and semanticTokensProvider filters it by language bucket. Extend the existing selector at this task with file-scheme HTML and supported Jinja language IDs only after confirming the actual host language identifiers (HTML works without a third-party Jinja extension). Do not claim arbitrary template files or other virtual URI schemes; qualify authorized remote file routes via the owning host. Do not enable Python/JS semantic token buckets or Python/JS diagnostic domains for template documents. Keep language status selector behavior and other languages unchanged.

`python/lsp_server.py::_compute_completion` is reached through the existing `_document_feature` capture path. Add template dispatch to this existing handler and the existing definition/hover handlers only for proven template roles and supported navigation/metadata. Do not install a second LSP or completion provider. The handler obtains one authorized captured source, calls `editor_service` → `template_context` → existing typed C07 schema/registry/template lookups, translates exact raw span to LSP UTF-16, checks currentness and returns native CompletionList/TextEdit (or no result for an unsupported role). HTML outside proven Jinja tokens returns no Frappe candidate; comments/raw blocks, unauthorized paths, unsupported language, stale response, unknown role and malformed ranges yield no guessed edit. F043/F044 extend the same context resolver and dispatch, not separate registrations. Existing F020 embedded JS still routes through the existing JSON/embedded path.

Add real LSP subprocess coverage for authorized `.html` template open/change/completion/definition with Unicode and CRLF, ordinary HTML/no template negative, unknown/ambiguous context, stale buffer and preserved unrelated JS/Python completion. Native host test: actual language client attached to a file in the approved fixture, request completion inside `{{ ... }}` and a filter; accept one exact span, no Frappe completion in plain HTML/comment/raw region, no duplicate completion contribution or diagnostics leakage. F043 checks known versus unknown field and exact quoted replacement; F044 checks nested loops, shadowing, restore outer owner and else/post-loop suppression via this same transport. Tests assert no rendering/live lookup or duplicate source index.

On the reference checkout, `did_open/did_change/did_save/did_close` all call `_queue_document`; `_prepare_document` currently prepares only Python/JS but also scans dotted literals and requests semantic tokens for other accepted documents. Route template capture through the same buffer lifecycle with a static template-specific preparation branch; skip the unrelated dotted-string fallback, Python/JS fact/token/diagnostic roles and code lenses. Dispose the captured template facts on close/revision change, keep disk and unsaved overlay revisions distinct, and never materialize all schema or template metadata. The `common/server.ts` language client already consumes the selector; no independent client or new lifecycle listener. The real host test must exercise open/change/close, not only a direct helper.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_server.py` | 1 |
| `python/tests/test_template_context.py` | 35 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |


### SIDX-01 — index consumer constraint

Selected template context/export lookup; B27 bounded fallback. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F042 — Frappe Context Suggestions**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_completion has no Jinja dispatch; typescript/src/common/utilities.ts: getDocumentSelector excludes HTML/Jinja.

Gap to close (verify actual checkout): No Frappe Jinja context or custom method/filter suggestions.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Offer supported Jinja methods, filters and context names from static metadata. Additive r0.1.1 requirements: RF-P02-C032: Version-qualified methods/filters, known document fields and nested scoped child loops; recognize actual embedded language roles and source ranges; navigation when verified; no arbitrary JSON parsing or runtime import/eval.

Negative/edge cases: Unknown filter; custom app registration; template inheritance; no imports/execution. Additional explicit edge/negative acceptance: RF-P02-C032: Unknown template context, malformed embedded source or unsafe expression → No evaluation or invented completion; safe range handling

**Implementation contract — apply this exact approved behavior to the existing owners:**

Offer context names and version-qualified registered Jinja exports, not the Python API surface or a complete F021 list. Original examples frappe.format, frappe.db.get_value, frappe.get_doc, frappe.utils.*, frappe.render_template are candidates only where the actual Jinja safe namespace exposes them for the selected version/context; no guessing callable members from Python existence. Use shared static registry/HookSpec facts and qualified Jinja methods/filters declarations (literal supported forms); resolve exact names, roles and source targets via index without loading modules or evaluating hook expressions. Unknown export, version, opaque hook, unresolved binding or ambiguous effective registration stays unknown; show individual proven contributions with app provenance, effective winner only from qualified order. Distinguish method/namespace and filter pipe contexts from general local names, filter args and unrelated text; expose static signature/description only where proven; no wildcard expansion of unqualified namespace. Inheritance/include/import/macro contexts require a statically proven authorized target, verified language semantics and actual context transfer; respect with/without context, lexical shadowing and block boundaries, no invented inherited `doc`, no loading outside approved root or transitive unrestricted scanning. Cyclic/missing/dynamic templates become incomplete/unknown. Embedded JS/condition roles route to F020 and existing parser for proven properties, with reversible maps; malformed escapes or unsafe dynamic expressions cannot yield false ranges or completion. No new diagnostic, custom script editor, rendering or live source lookup. Proven methods/filters and template paths may navigate through F041, not generic string matching.

**Receipts:** A07-AUTH01/02/04/05/06/07; A07-C032/C025/NF12/E01.

**Owner:** C13; collaborators C12 C06 C07 C25; budget context B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29; Technical verification requirements G01 G02 G03 G04 G07 G08 G11 G13 G14 G16 G17.

**Acceptance:** 12 original parent records; 23 planned scenario families. Synthetic fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/templates.md; developer-docs/templates.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Qualified Jinja context, globals, filters and embedded-role routing. No new effect authority.

### Common feature-group implementation constraints

#### Shared boundary

C13 owns template context, lexical facts and source maps; C06/C07 supply the shared schema, versioned registry, source index and observations, C12/C25 project existing native editor and host surfaces. Reuse A01's exact source capture, P04-C decoded/raw mapping and A02 F041 references (candidate supplements); no competing index, parser pool, persistence owner, runtime rendering or imports. A Jinja-aware tolerant static syntax front end and lexical model are required, with actual grammar/engine selection and incomplete-input recovery qualified before implementation claims. Distinguish HTML/plain text, comments, raw blocks, expression/statement tokens, filter names, and proven embedded language roles; respect delimiters in quoted expressions and verified escapes, never run Jinja, Python, JS, callable, get_doc or render_template to discover facts. Embedded roles follow actual source metadata (including existing P04-C and F020 role allowlist); do not parse arbitrary JSON strings as code, recursively decode unknown formats, or create another editor for native Desk records. Navigation only through F041 verified facts; F076 preview only; CodeLens F008/F062 remain RF-P08. Capture authorized canonical source identity, app/Bench and session, source revision/overlay, role and registry/schema/template dependencies including negative lookup; scope and version changes invalidate results; reject stale/cancelled responses. No discovery of live site data, arbitrary filesystem access or implicit writes. Native explicit completion inserts only proven span content into captured buffer, preserving surrounding quotes, escapes, newline and unrelated source; no automatic file edit, execute, save or other effects. For decoded source compose exact boundary maps to raw host source then LSP UTF-16, reject malformed or unmappable fragments. Existing budgets and P19/P20/CRC precedence remain unchanged. B02–05/B25–29 apply as appropriate, B06 only where new paged projection exists, B07 graph only, B21 first-page queries only when applicable; no universal new native LSP cap. DOC-01 governs eventual verified user/developer documentation; no feature status promotion. F021 remains blocked.


#### Qualification boundary

Actual supported Jinja versions, safe export inventory, custom hook registration shape and effective ordering, Print Format/Web View binding, context propagation, lexical scope/grammar recovery, Table MultiSelect relationship and raw/decoded mapping are implementation-stage proof obligations. Existing preserved source receipts are not a complete Jinja export inventory. No new diagnostic or execution authority. Use the narrow existing selector/dispatcher paths below; choose a static grammar only after actual suitability and dependency compatibility checks. F008/F062 CodeLens ownership remains RF-P08.


### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `typescript/src/common/utilities.ts` | Extend existing language client selector for actual qualified HTML/Jinja file roles; no broad language or URI fallback. |
| `python/lsp_server.py` | Existing completion/definition/hover dispatch for statically proven Jinja role via editor_service only. |
| `python/tests/test_server.py` | Real LSP template route regression and exact insertion range tests. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/template_context.py | conditional CREATE or reuse existing owner | C13 | F042 only: C13 static lexical context only; no template execution. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F042 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_template_context.py | conditional CREATE or reuse existing owner | VERIFY | F042 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/templates.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F042 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/templates.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F042 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F042` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F043 -->

## 51 — I-F043: Document Field Suggestions

Prerequisite: I-F042. Components: C13 C12 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Editor integration
Extend the native template completion/navigation path established by F042; use the same authorized capture, UTF-16 mapping, static parser and query service. Run the corresponding fixture through the actual LSP and native completion surface; assert exact role/owner and insertion range, no template rendering or new provider registration.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_server.py` | 1 |
| `python/tests/test_template_context.py` | 30 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |


### SIDX-01 — index consumer constraint

Selected exact schema context/fields, no full prepared schema map. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F043 — Document Field Suggestions**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_completion and typescript/src/common/utilities.ts: getDocumentSelector lack HTML/Jinja support.

Gap to close (verify actual checkout): Existing effective schema service does not infer linked Print Format/Web View context or provide template field completion.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Suggest document fields in template contexts with known schema.

Negative/edge cases: Unknown doc, shadowed variable, inherited scope, null value.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Resolve Print Format .html and Web View contexts from actual proven linked DocType metadata or explicit static context evidence, not file name, arbitrary `doc`, or live record contents. Retain provenance and distinguish base from effective custom metadata per shared F019/schema contract; unknown/ambiguous linked DocType withholds field candidates, partial schema can expose known fields with incompleteness. Bind lexical variables to proven document facts only; shadowed local scalar, null/unknown value, dynamic selector or macro argument without evidence cannot inherit the root schema. A nullable field on a proven document still has a schema identity; this is not runtime presence or non-null certification. For `doc.<fieldname>` offer exact value-role fields including eligible table fields and qualified standard fields; do not present layout/non-value field as value, guess link dereference, or treat field labels as identifiers. For `doc.get_formatted("field")` recognize exact qualified method and argument role and use proven field names, preserve quote form and replace literal content only. Do not suggest fields inside arbitrary string or unproven receiver/method. Proven `set` alias or context transfer carries owner only with lexical/assignment evidence; unknown/reassigned/shadowed alias drops inference. Use F041 exact schema source spans for definition/reference/Peek; inherited or custom field provenance shown, no live DB/site calls or independent schema cache.

**Receipts:** A07-AUTH01/02/03/05/06/07/08; A07-C032/C025.

**Owner:** C13; collaborators C12 C06 C07 C25; budget context B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29; Technical verification requirements G01 G02 G03 G04 G07 G08 G11 G13 G14 G16 G17.

**Acceptance:** 9 original parent records; 21 planned scenario families. Synthetic fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/templates.md; developer-docs/templates.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Known document schema context and field-name insertion. No new effect authority.

### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/test_server.py` | Existing actual template transport/host tests for this task only. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/template_context.py | conditional CREATE or reuse existing owner | C13 | F043 only: C13 static lexical context only; no template execution. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F043 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_template_context.py | conditional CREATE or reuse existing owner | VERIFY | F043 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/templates.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F043 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/templates.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F043 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F043` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F044 -->

## 52 — I-F044: Child Table Loop Awareness

Prerequisite: I-F043. Components: C13 C12 C06 C07 C25.  Resource budgets: B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29.

### Editor integration
Extend the native template completion/navigation path established by F042; use the same authorized capture, UTF-16 mapping, static parser and query service. Run the corresponding fixture through the actual LSP and native completion surface; assert exact role/owner and insertion range, no template rendering or new provider registration.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_server.py` | 1 |
| `python/tests/test_template_context.py` | 30 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |


### SIDX-01 — index consumer constraint

Child table target lookup from proven lexical role, no global graph. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F044 — Child Table Loop Awareness**

Existing status: PENDING. Existing source evidence: python/lsp_server.py: _compute_completion; no Jinja path; existing Python/JS field inference is not template loop analysis.

Gap to close (verify actual checkout): No Jinja loop-variable child-table binding or completion.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Infer child-row schema inside scoped loops and support nested loops.

Negative/edge cases: Shadowing, empty table, dynamic loop source, unknown parent.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Recognize `for row in doc.items` only where captured expression resolves a qualified table role and exact child DocType; no inference from loop variable name or observed sample list. Use shared effective metadata for Table and Table MultiSelect only when the child-row relationship and grammar are qualified. Root and child owners stay distinct; row field names, formatted argument and navigation reuse F043 rather than a second field provider. Nested table loops bind each new name from the iterable's outer scope before body scope is introduced; same-name inner variable shadows only in its body, restores outer binding after endfor. Empty runtime table does not invalidate statically known row schema inside body, but no row value is assumed in else or after the loop; loop helper context is qualified independently, not child schema. A literal filtered iteration retains owner only if static transformation is proven to preserve element shape; unresolved filters, arbitrary calls, dynamic iterable, unknown parent, missing child metadata, non-table or unsupported unpacking produce unknown instead of guessing. Scope restoration, loop-local assignments, inherited blocks, macro parameters and includes follow qualified grammar, not Python lexical assumptions. Tolerant incomplete loops permit only proven prefix/body scope and exact token spans, unknown elsewhere; no execution, traversal of live rows or arbitrary depth scan without existing cancellation and resource bounds. Nested row and field references contribute only proven identities to F041, including same field spelling in multiple owners.

**Receipts:** A07-AUTH01/02/03/05/06/07/08; A07-C032.

**Owner:** C13; collaborators C12 C06 C07 C25; budget context B02 B03 B04 B05 B06 B07 B21 B25 B26 B27 B28 B29; Technical verification requirements G01 G02 G03 G04 G07 G08 G11 G13 G14 G16 G17.

**Acceptance:** 9 original parent records; 21 planned scenario families. Synthetic fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/templates.md; developer-docs/templates.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Lexical row binding for child-table and nested loops. No new effect authority.

### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/test_server.py` | Existing actual template transport/host tests for this task only. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/template_context.py | conditional CREATE or reuse existing owner | C13 | F044 only: C13 static lexical context only; no template execution. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_vscode/editor_service.py | conditional CREATE or reuse existing owner | C12 | F044 only: C12 projection for this feature only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_template_context.py | conditional CREATE or reuse existing owner | VERIFY | F044 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/templates.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F044 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/templates.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F044 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F044` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F005 -->

## 53 — I-F005: Patch Creation

Prerequisite: I-F044. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

Use the already implemented WP-06 `frappe/diagnostics/planPatchInsertion` and C31 independent patch ticket/receipt route from the existing `newPatchCommand`. The actual old command calls `ensureDir` and `writeFile` before registration validation; remove that bypass and the old direct app DTO iteration. Reuse SIDX app paging, exact reviewed preview and the existing guarded host adapter. The first diagnostic release already requires this integration; this task extends only the approved independent patch user workflow and its remaining tests.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 31 |
| `typescript/test/dxFeatures.test.ts` | 4 |


### SIDX-01 — index consumer constraint

Selected app/version/patch identity via bounded query; existing scaffold guard unchanged. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F005 — Patch Creation**

Existing status: COMPLETED. Existing source evidence: typescript/src/commands/scaffold_commands.ts: newPatchCommand; typescript/src/commands/scaffold_core.ts: sanitizePatchName, insertPatchIntoPatchesTxt, buildPatchStub; typescript/src/extension.ts: newPatch registration.

Gap to close (verify actual checkout): Interactive app, version folder, name and phase selection; writes execute stub and patches.txt. Runtime filesystem integration not verified.

Approved scope: Dependency — patch generation only as action helper.

Required result: Scaffold patch in selected app and phase, preserve file formatting and add one registration; validate preview then apply guarded edit.

Negative/edge cases: Existing file; duplicate/suffix/inline registration; stale buffer; unsupported section; rejected multi-file action per approved contracts.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Retain explicit indexed app/version/name/phase selection, existing sanitizer and exact buildPatchStub for valid reviewed inputs. Verify sanitized legal Python module segments, authorized existing app package, effective scope, source revision, actual guards and full preview before mutation. Use P11 sole ordered patch grammar and existing planPatchInsertion closed request, C12 purpose independent-patch-scaffold, C31 ordered finite operations (max six, four file targets), exact digest, one-use ticket and receipt. Preserve valid existing patch as open-only; valid unique matching registration same phase/suffix means create missing module/package only; ambiguous/repeated/inline/phase mismatch denies. Missing/empty registry uses both headers; legacy pre append; legacy post only reviewed conversion; preserve BOM/newline/case/comments/execution keys. Existing required descendant directory/init creation remains conditional on actual C31 guards. Registration last; no parallel write or atomicity claim; buffer/disk mode fixed, pending-save distinct from committed. Stop on stale/failed/unknown, report actual partial outcomes, optional identity-bound cleanup only under approved C31; no automatic retry, patch/migrate execution or old parser fallback. Prospective closure and CRC retention/invalidation remain controlling. Diagnostic F061/register actions retain narrower authority; no new action ID, path permission or separate write API.

**Source receipts:** S01 S02 E40 E41; P11-A C31; P17-A; P20-B C12/CR22/C31; CRC CR-C06/CR-C-T07.

**Owner:** C19; collaborators C28 C06 C07 C16; applicable resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; existing Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 existing parents, 26 planned scenario families. See fixture and exact per-scenario oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Independent patch scaffold integration (existing C31, not a replacement contract). No new effect authority.

### Common feature-group implementation constraints

#### Common insertion and verification boundary

Explicit native user-selected insertion into a current JS buffer, exact range and native tab stops; no background command, live requests, source save, additional workspace edits or diagnostic action. Preserve existing native handler completion and independent scaffold UI. Candidate rendered examples are resolved fixture text, not packaged snippets or implementation. Version-specific unsupported variants withheld, no invented API inventory. RF-P02-DOC-01 and existing documentation destinations apply. All scenarios NOT RUN.


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F005 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F005 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F005 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F005 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F005 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F005 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F005 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F005` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F022 -->

## 54 — I-F022: `frappe.ui.form.on` (Form script boilerplate with `refresh`, `validate`, etc.)

Prerequisite: I-F005. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Discoverable template selection

The reference `typescript/src/extension.ts::showQuickMenu` offers only New Patch, New Whitelisted API/Job and Fixture Filter; `scaffold_commands.ts` has explicit native pickers and `scaffold_core.ts` pure stub builders. Add a single command `frappe-vscode.insertTemplate`, contributed in `package.json` and registered exactly once through the existing `registerCommand` and extension subscriptions. Add one "Insert Frappe Template" entry to the existing Frappe Quick Menu and Command Palette. Use `scaffold_commands.ts` to capture the active editor/URI, language, document instance/version and selected span; call C19's existing picker flow and pure template builders in `scaffold_core.ts`. Query bounded existing C06/C07 context/registry where the actual variant requires it; do not reintroduce `getDataFromServer()` bulk DTO or independent semantic scanning. At F022 expose only the completed form template. F023–F025 and F027–F029 add their qualified choices to the same catalogue at their own tasks. F026 keeps its existing whitelist/queue command; reuse shared builders but do not duplicate it or replace explicit clipboard/generation behavior. F030–F032 may expose qualified literal snippets via the same picker; guarded source registration remains its independent reviewed planner. F033 retains fixture command. F071–F073 retain their own explicit guarded workflows. Do not expose unimplemented choices.

At selection time and again immediately before insertion recheck active editor identity/version, language, authorized scope, exact replacement range, current context/version and native insertion capability. Cancel/changed editor/stale range/unsupported role => no edit. Use `SnippetString` with distinct source-literal and snippet-metacharacter escaping; native tab stops, one edit/undo unit, no save/execute/secondary write. Render only the chosen snippet, not a full workspace catalogue. Test through actual Command Palette/Quick Menu and real editor selection with native VS Code; assert one registration, only current qualified choices, exact text and tab order, escape/cancel/stale/unsupported language zero writes, no regression to existing handler-key completion. Shared pure builder tests assert rendered variant strings; mocks do not prove native insertion.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/dxFeatures.test.ts` | 22 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |

**Feature F022 — `frappe.ui.form.on` (Form script boilerplate with `refresh`, `validate`, etc.)**

Existing status: PARTIAL. Existing source evidence: python/lsp_server.py: _compute_completion handler_key branch inserts lifecycle method snippet; python/frappe_engine/registry/js_apis.py: frappe.ui.form.on method metadata.

Gap to close (verify actual checkout): Handler snippets within existing form registration, not full form-script boilerplate snippet. No contributed snippet file.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Expand form event snippet with valid DocType placeholder and event handler structure.

Negative/edge cases: Existing indentation; JS vs unsupported language; quoted Unicode; no unwanted duplicate insertion.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use C19 native explicit snippet insertion, shared versioned registry and A01 context facts for DocType suggestions; retain existing handler-key completion rather than insert a second registration inside its handler object. Full form block at a suitable JS statement position includes refresh and validate with frm parameter and editable bodies, qualified other event choices only; no invented field/event or automatic insertion. Preserve user-selected replacement span, native indentation/newline and literal escaping separately from snippet metacharacter escaping. Unknown context permits only qualified generic explicit template where safe, never guessed DocType; do not offer context-specific completion on unsupported language/role. Native tab order DocType then handler body stops then final cursor. No duplicate insertion on cancel/stale selection or repeated delivery; explicitly requested separate insertion is not blanket deletion/deduplication of user code.

**Source receipts:** S05 E05 E15 E24 E45 T08; P01-B1 F022.

**Owner:** C19; collaborators C28 C06 C07 C16; applicable resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; existing Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 existing parents, 13 planned scenario families. See fixture and exact per-scenario oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Full form registration boilerplate. No new effect authority.

### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `package.json` | One contributed frappe-vscode.insertTemplate command; preserve existing activation and contributions. |
| `typescript/src/extension.ts` | Register one template picker command, Quick Menu entry and disposable; no other feature activation. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F022 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F022 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F022 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F022 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F022 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F022` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F023 -->

## 55 — I-F023: `frappe.call` / `frappe.xcall` (Async & callback variants)

Prerequisite: I-F022. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/dxFeatures.test.ts` | 26 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |

**Feature F023 — `frappe.call` / `frappe.xcall` (Async & callback variants)**

Existing status: PENDING. Existing source evidence: python/frappe_engine/registry/js_apis.py: frappe.call/xcall metadata; python/lsp_server.py: call_method completion.

Gap to close (verify actual checkout): Method completion/signature support does not supply async and callback snippets. package.json has no snippets contribution.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Expand callback and async call variants with correct method/args placeholders.

Negative/edge cases: Controller vs dotted endpoint; escaping; incomplete args; avoid unproven API signature.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use explicit JS callback object and string overload plus async call and xcall variants only in qualified roles. Frozen v15 xcall takes method, params, resolves message; do not blindly generate additional type/options from broad registry; call callback receives response, await call response message only after supported thenable is qualified. Use args object with editable argument values; no fabricated signature/permissions; A02 F040 supplies proven endpoint and controller distinction, with frm.call only in proven controller context. No implicit await at synchronous statement scope: use qualified callback template or existing async context, do not rewrite surrounding function. Escape method literal and snippet metacharacters; unresolved/dynamic method remains editable, no network probe or credential collection. No invocation, debug, or endpoint creation during expansion. F021 inventory remains blocked.

**Source receipts:** S04 S07 S08 S09 S10 E37 E39; A02 F040.

**Owner:** C19; collaborators C28 C06 C07 C16; applicable resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; existing Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 existing parents, 17 planned scenario families. See fixture and exact per-scenario oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Version-qualified call/xcall templates. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F023 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F023 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F023 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F023 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F023 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F023` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F024 -->

## 56 — I-F024: `frappe.db.get_value` / `frappe.db.get_list`

Prerequisite: I-F023. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/dxFeatures.test.ts` | 26 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |

**Feature F024 — `frappe.db.get_value` / `frappe.db.get_list`**

Existing status: PENDING. Existing source evidence: python/frappe_engine/registry/js_apis.py; python/lsp_server.py: db_doctype/db_field completion.

Gap to close (verify actual checkout): No get_value/get_list boilerplate snippet provider or contribution.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Expand db.get_value and db.get_list examples using version-qualified argument roles.

Negative/edge cases: Single context; ambiguous field; incomplete selection; unsupported version.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use JS db.get_value(doctype, filters, fieldname[, callback, parent_doc]) and db.get_list(doctype, args) only under qualified version and context; list args uses fields, filters, explicit bounded limit in example. get_value callback consumes r.message directly, await receives response then message; get_list resolves message array. Never substitute server Python signature or pretend list result has message. Reuse DocType and field roles and capture from A01; single DocType case distinguishes qualified single-value API guidance without silently changing selected method or adding a new feature. Child parent context explicit only when verified; do not invent parent or bypass permission. Ambiguous field/owner and incomplete argument choice remain editable or withhold contextual variant; unknown version withhold unsupported variant. No query executed, no SQL construction, get_all substitution, implicit site change or data cache. Native explicit snippet insertion only.

**Source receipts:** S03 S06 E11 E15 E32 E33; VCP-04; A01 F018/F019.

**Owner:** C19; collaborators C28 C06 C07 C16; applicable resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; existing Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 existing parents, 17 planned scenario families. See fixture and exact per-scenario oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Version-qualified database query templates. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F024 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F024 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F024 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F024 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F024 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F024` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F025 -->

## 57 — I-F025: `frm.add_custom_button`

Prerequisite: I-F024. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/dxFeatures.test.ts` | 23 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |

**Feature F025 — `frm.add_custom_button`**

Existing status: PENDING. Existing source evidence: package.json and python/lsp_server.py: no add_custom_button snippet insertion branch found.

Gap to close (verify actual checkout): Requested standalone snippet absent.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Expand add_custom_button with callback and optional group using proper translation idiom.

Negative/edge cases: Nested callback; escaped label; insertion in wrong language; no automatic execution.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use verified frm receiver or explicit generic snippet in appropriate JS context; qualified v15 label, callback, optional group. Translate literal label and group independently with __(), not concatenate strings or translate callback; preserve raw vs cooked text and escape both JS and snippet grammar. Support ungrouped/grouped variants with editable callback and final cursor; nested callback keeps its own lexical receiver and indentation, do not infer outer frm when shadowed. No automatic event registration, click, form save, network request or Desk action. Unknown receiver/version or unsupported language withhold contextual variant, do not insert into strings/comments. No duplicate insertion via provider or stale action; preserve user source outside exact selection.

**Source receipts:** S11 E15 E45; P16 translation; VCP-46/47; A01 F019.

**Owner:** C19; collaborators C28 C06 C07 C16; applicable resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; existing Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 existing parents, 14 planned scenario families. See fixture and exact per-scenario oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Custom button templates with translation. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F025 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F025 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F025 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F025 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F025 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F025` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F026 -->

## 58 — I-F026: `@frappe.whitelist()` (Standard and `allow_guest=True` variants)

Prerequisite: I-F025. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Connect the independent scaffold planner to the existing command

The reference `newWhitelistedApiCommand` inserts a snippet into Python or directly appends to `api.py` via `fs.writeFile`, and can silently fall back to clipboard. Keep its existing command ID and Quick Menu route; capture the active client/session and exact authorized source/app identity through the existing host context, and pass a typed request to the pure C28 planner. Do not leave the raw write path callable. Selected-buffer insertion remains a native reviewed operation, clipboard is an explicit choice, and app-file creation/append requires the already implemented S02/C16 guarded effect owner.

Add one private read-only LSP preparation request `frappe/scaffolds/prepare` in the existing `lsp_server.py`, with a bounded closed union of implemented variants. Base fields: `session`, `request_id`, `kind`, `source_ref` (server-issued current scoped source or app selection identity), `revision` (current captured document instance/version or indexed source digest), and `choices` (variant-specific validated literal values only). Reject unknown fields, stale identities, unauthorized source/app, unknown variant, raw user path/command/edit payload and missing context. At F026 support only `whitelist` with reviewed legal function identifier, authenticated/explicit guest choice, selected insertion/copy/app-file mode and existing qualified template choice. Server resolves target within current authorized scope, invokes `scaffold_plans.py` and returns bounded typed `status`, `reason`, `plan_ref`, `digest`, target/source observations and exact preview or literal snippet/clipboard result. Each target is resolved by the existing owner; no filesystem mutation or command execution in Python transport. Preview includes exact old/new source and expected identity, not authority to apply.

Use one existing TypeScript C19 command adapter, not a generic effect endpoint. On confirm, recapture the same session/source/current revision and obtain a fresh equivalent preview before C16 admits the selected source effect. The C16 owner retains atomic mutation guards, explicit confirmation, currentness, effect receipt and partial-outcome rules; consume a host-local reviewed intent once. Any digest/identity mismatch, unsupported atomic guard or failed revalidation denies the effect. No use of C31 patch-only directory authority, no new diagnostic action, no arbitrary resource RPC. A closed variant is added only when its feature is implemented. F071 reuses the whitelist planner/model, F072 adds scheduler planning, F073 adds schema declaration/drift preview. Literal hook/template variants use the same read-only planner if they require semantic planning; native insertion remains range-guarded and no write through transport.

Test the actual existing command through native selection and real Python request handling: legal authenticated insertion, exact literal/escape, explicit guest review, cancellation/unknown/stale/denied and malformed request rejection, guarded app-file preview/receipt or safe unavailable, and no `fs.writeFile` bypass or automatic clipboard. Keep the existing `frappe/diagnostics/planPatchInsertion` unchanged.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 20 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/dxFeatures.test.ts` | 6 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |

**Feature F026 — `@frappe.whitelist()` (Standard and `allow_guest=True` variants)**

Existing status: COMPLETED. Existing source evidence: typescript/src/commands/scaffold_commands.ts: newWhitelistedApiCommand selects authenticated or guest; typescript/src/commands/scaffold_core.ts: buildWhitelistedApiStub; typescript/src/extension.ts: registered command.

Gap to close (verify actual checkout): Both requested variants available via interactive VS Code snippet insertion (not a static snippet file). Scope is template generation, not automatic endpoint exposure.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Expand standard whitelist and explicitly selected guest variant.

Negative/edge cases: Guest variant never default; existing decorators; invalid signature; approved security guidance unaffected.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Retain existing command and exact qualified stub for valid reviewed new function names (including Python keyword rejection beyond existing ASCII regex). Authenticated variant is recommended/default; guest is separately explicit, labeled exposure review, never automatic or inferred. Stub type annotation is an editable example, not inferred caller contract; authenticated ToDo permission check is existing example, not proof of authorization for arbitrary endpoint/data. Guest comment is not a safeguard; approved FR-SEC-002 and related native/annotation/HTTP-effect diagnostics remain operative with current VCP precedence. In a current Python declaration scope, insert explicit complete block with native stops, no duplicate decorators or name collision in same scope. Existing decorated function or conflicting/incomplete signature requires user review; do not silently rewrite it. Preserve existing clipboard route only on explicit user action with clear copied status. Existing app api.py creation/append route remains separate guarded host effect: resolve authorized indexed app, exact target/revision, check import binding, name conflicts, trust/containment/symlinks, preview exact create/append and confirm; preserve existing bytes and report actual result. No reuse of raw fs.writeFile without those guards, no implicit save, no automatic imports into unrelated files. C31/CR22 patch-specific transport cannot be repurposed for API scaffold. No new action ID, path or generalized multi-file transport permission. Actual qualification of guarded app-file route required before it is enabled; native selected insertion is independent. No HTTP registration/test request, execution or live exposure during generation.

**Source receipts:** SA04-01–04; P01-B1 F026; P09-A/B; P15-A/B; P17-A/P20-B; A02 F040; F071 separate.

**Owner:** C19; collaborators C28 C06 C07 C16; existing resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 approved parent requirements, 17 planned scenario families. Exact fixture and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Whitelist boilerplate — retain explicit authenticated/guest variants. No new effect authority.

### Common feature-group implementation constraints

#### Shared insertion boundary

Use explicit native snippet selection, exact current Python buffer/range, native indentation and stops, separate literal and snippet escaping. Preserve existing semantic ownership and diagnostic rules. No site, network, database, terminal, save or persistence effect from selection or expansion. F026 existing app-file route is separately qualified and guarded; no new effect protocol or permission granted here. The examples are resolved fixture text, not executable implementation. Source-only metadata does not certify permissions or installed runtime behavior. Unknown API capability withholds unsupported variants; F021 unchanged. RF-P02-DOC-01 controls eventual documentation.


### Additional scoped integration paths

| Path | Required change |
|---|---|
| `python/lsp_server.py` | Narrow pure scaffold request dispatch for implemented feature only; no generic write/effect endpoint. |
| `typescript/src/extension.ts` | Pass current authorized session/client to existing C19 command, no unrelated registration. |
| `typescript/test/host/diagnosticsHost.test.ts` | Real native command/selection, current preview and guard/no-effect regression. |
| `python/tests/test_server.py` | Actual LSP read-only scaffold route, exact variant fixture and rejection test. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F026 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F026 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F026 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F026 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F026 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F026 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F026 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F026` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F027 -->

## 59 — I-F027: `frappe.get_all` / `frappe.get_list` / `frappe.qb.get_query`

Prerequisite: I-F026. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/dxFeatures.test.ts` | 24 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |

**Feature F027 — `frappe.get_all` / `frappe.get_list` / `frappe.qb.get_query`**

Existing status: PENDING. Existing source evidence: python/frappe_engine/registry/py_core.py and py_db.py; python/lsp_server.py: API/argument completion.

Gap to close (verify actual checkout): Registry entries not standalone get_all/get_list/qb.get_query snippets.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Expand get_all/get_list/qb.get_query variants only for supported versions.

Negative/edge cases: Permission-bypass distinction; unavailable API; filter placeholder syntax.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use existing registry and resolved schema facts for explicit native Python templates for frappe.get_list, get_all and qb.get_query; supported version/signature controls, no separate API registry. Default list choice uses get_list, explicit fields and finite page length, editable typed filter values. get_all is explicit permission-bypassing selection with visible warning and finite page length; do not imply passing ignore_permissions=False restores checks. Frozen v15 get_all sets ignore_permissions=True and defaults limit_page_length to 0 if absent. Frozen QB Engine signature lacks ignore_permissions/ignore_user_permissions/user/or_filters/db_query_compat from broader registry; use only qualified arguments and label direct query construction as not equivalent to permission-filtered get_list. Default QB template builds a read query only, does not append run automatically; no update/into/delete/for_update, raw SQL or interpolation in generated templates. List/dict filters remain structured and version-qualified, no unsupported syntax, no guessed child/linked fields or permission inference. Unknown metadata gives generic explicitly editable template only where API is qualified; unknown API version withholds version-specific template. Preserve A01 parser/field context and A02 signature resolution; no live data/query on insertion.

**Source receipts:** SA04-03,05–08; P01-B1 F027; A01 F018–020; P09/P13/P15; VCP current scope.

**Owner:** C19; collaborators C28 C06 C07 C16; existing resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 approved parent requirements, 15 planned scenario families. Exact fixture and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Python ORM and Query Builder templates. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F027 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F027 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F027 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F027 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F027 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F027` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F028 -->

## 60 — I-F028: `frappe.db.get_value` / `frappe.db.set_value`

Prerequisite: I-F027. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/dxFeatures.test.ts` | 26 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |

**Feature F028 — `frappe.db.get_value` / `frappe.db.set_value`**

Existing status: PENDING. Existing source evidence: python/frappe_engine/registry/py_db.py; python/lsp_server.py: API/argument completion.

Gap to close (verify actual checkout): No get_value/set_value call boilerplate snippet.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Expand get_value/set_value with correct arguments and mutation labeling.

Negative/edge cases: Single vs regular; missing name; no command execution; version-specific roles.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Generate qualified frappe.db.get_value scalar, multi-field as_dict and reviewed filter variants, with exact v15 positional role and no-result None distinction; do not force destructuring when absent. Use known Single metadata for get_value(doctype, None, field); optional qualified get_single_value only as existing registry alternative, not a new feature. For regular set_value use exact nonempty document name and explicit field/value or explicitly chosen dictionary; distinguish mutation from reads and warn that direct update bypasses document events and is not an application permission check. Never default to empty/all-record filter, None name for regular DocType or filter-based bulk update; no update_modified=False, commit, ignore permissions or automatic execution. Single write uses qualified set_single_value where available rather than deprecated set_value Single form in frozen v15; withhold if not qualified. Do not auto-convert regular and Single roles, assume unknown schema or invent runtime record. Return from set_value is not document or success proof. No site lookup/DB mutation by expansion. Preserve existing security/transaction diagnostics.

**Source receipts:** SA04-09–11; P01-B1 F028; A01 F018–020; P09/P15 security and transactions.

**Owner:** C19; collaborators C28 C06 C07 C16; existing resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 approved parent requirements, 17 planned scenario families. Exact fixture and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Database value read/write templates. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F028 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F028 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F028 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F028 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F028 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F028` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F029 -->

## 61 — I-F029: `frappe.get_doc` / `frappe.new_doc`

Prerequisite: I-F028. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `typescript/test/dxFeatures.test.ts` | 25 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |

**Feature F029 — `frappe.get_doc` / `frappe.new_doc`**

Existing status: PENDING. Existing source evidence: python/frappe_engine/registry/py_core.py; python/lsp_server.py: API/argument completion.

Gap to close (verify actual checkout): No get_doc/new_doc call boilerplate snippet.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Expand get_doc/new_doc examples for existing and new document contexts.

Negative/edge cases: Dictionary vs name overload; Single; no persistence side effects from expansion.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Offer qualified frappe.get_doc(doctype, name) for known regular retrieval, get_doc(doctype) for proven Single, and distinct get_doc(mapping) / get_doc(**kwargs) new-document construction shapes. Prefer frappe.new_doc for new regular document; explicit legacy mapping/kwargs examples preserve requested overloads, labeled construction not retrieval. Use existing schema facts to populate only proven fields, editable value expressions and correct Document receiver; no invented record name, automatic insert/save/submit/commit or ignore_permissions. Unknown Single status does not authorize one-argument existing retrieval. New_doc defaults are applied only if developer later executes code; do not claim construction performs no possible Frappe internal reads at runtime. No runtime calls from expansion. Parent_doc/parentfield and as_dict are qualified optional roles only; do not treat dictionary output as Document receiver; no automatic child linkage or invalid field guess. Retrieval is not automatic permission checking; no permission certification, locking or for_update default. Keep F021 blocked and A01 receiver inference authoritative.

**Source receipts:** SA04-12–14; P01-B1 F029; A01 F018–020; P09/P15.

**Owner:** C19; collaborators C28 C06 C07 C16; existing resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 approved parent requirements, 16 planned scenario families. Exact fixture and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Document retrieval and construction templates. No new effect authority.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F029 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F029 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F029 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F029 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F029 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F029` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F030 -->

## 62 — I-F030: `doc_events` dictionary boilerplate

Prerequisite: I-F029. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Existing command integration
Extend the existing C19 workflow and the closed `frappe/scaffolds/prepare` request with the `doc-event` variant: selected qualified DocType/event/handler and literal map role; preserve existing shape/order, no registration execution. Resolve only source/app/schema identities through current shared lookups. The server returns a pure preview with captured revisions; revalidate before native insertion or a separately authorized C16 effect, as defined at F026. Do not expose a general write API or reuse the patch-only transport. Preserve the original detailed feature-specific guards below. Test the actual request and selected native workflow, including stale/denied/unsupported/no-write and the exact existing feature oracle.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 20 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/dxFeatures.test.ts` | 5 |
| `typescript/test/host/diagnosticsHost.test.ts` | 2 |


### SIDX-01 — index consumer constraint

Selected HookSpec and ordered registration rows; exact source read only as needed. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F030 — `doc_events` dictionary boilerplate**

Existing status: COMPLETED. Existing source evidence: python/frappe_engine/registry/hooks.py: doc_events HookSpec.snippet; python/lsp_server.py: _hooks_py_completion_items uses InsertTextFormat.Snippet.

Gap to close (verify actual checkout): Versioned hook-context boilerplate available.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Generate doc_events dict with valid lifecycle example and handler signature.

Negative/edge cases: Wildcard, tuple key, list of handlers; merge without overwrite; unknown event/version.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse existing HookSpec, versioned event catalogue, LSP hook cursor context and P08 evaluation/provenance. Offer a full declaration only for a proven absent module-level hook in a verified package-root hooks.py or approved explicit snippet context. In a proven existing literal map insert the selected key or event or append one handler in the correct container; use exact current source range and native insertion, preserve comments, ordering, unrelated keys and repeated original registrations. Existing scalar handler plus a distinct selected handler needs an explicit preview of the scalar-to-list replacement; keep the original first. No overwriting key, no second effective assignment, no speculative edit of aliases, dynamic or recovered shapes. Duplicate requested registration is a no-op/review, not automatic dedup of existing handlers. Tuple DocType keys, wildcard and scalar/list/tuple handler forms retain their distinct roles; only offer a qualified literal variant when context and version prove it. Never change tuple grouping or flatten wildcard into specific registration. Basic handler signature example def on_validate(doc, method): ... uses VCP-03 base positional shape; choose lifecycle event with known compatible context, event-specific forwarded shapes only where proven. Handler example is separate explicit Python insertion/preview, not automatic file creation or invocation. F021 unresolved; no inferred callable inventory. Existing HK diagnostics (including opacity, signature, event and policy rules) remain authoritative; an unknown event/version or conflicting/incomplete proof withholds context-specific template or gives explicit review, never claims unsupported from clamped default. No automatic hook migration, site lookup, handler execution or save.

**Source receipts:** SA05-01,05,06; P01-B1 F030; P08-A/B/C; VCP-03/11; P17/P20; A02 F039.

**Owner:** C19; collaborators C28 C06 C07 C16; existing resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 approved parent requirements; 16 planned scenario families. Exact fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Doc-event hook snippet and additive registration. No new effect authority.

### Common feature-group implementation constraints

#### Shared insertion boundary

Reuse captured current source, hook cursor role and existing native snippet/command interfaces. Literal source escaping and native snippet escaping are separate. For current exact literal merge use explicit selection/preview; preserve existing source and unrelated bytes, no broad rewrite. P17/P20/CRC diagnostic action transport is not a new independent scaffold permission. No implicit save, execution, export, import, migration, site/network/DB request. Documentation follows RF-P02-DOC-01; actual behavior and version qualification remain unverified.


### Additional scoped integration paths

| Path | Required change |
|---|---|
| `python/lsp_server.py` | Narrow pure scaffold request dispatch for implemented feature only; no generic write/effect endpoint. |
| `typescript/src/extension.ts` | Pass current authorized session/client to existing C19 command, no unrelated registration. |
| `typescript/test/host/diagnosticsHost.test.ts` | Real native command/selection, current preview and guard/no-effect regression. |
| `python/tests/test_server.py` | Actual LSP read-only scaffold route, exact variant fixture and rejection test. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F030 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F030 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F030 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F030 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F030 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F030 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F030 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F030` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F031 -->

## 63 — I-F031: `scheduler_events` (`all`, `daily`, `hourly`, `weekly`, `monthly`, `cron`)

Prerequisite: I-F030. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Existing command integration
Extend the existing C19 workflow and the closed `frappe/scaffolds/prepare` request with the `scheduler-hook` variant: selected supported frequency or cron, exact target and role; no activation or invented grammar. Resolve only source/app/schema identities through current shared lookups. The server returns a pure preview with captured revisions; revalidate before native insertion or a separately authorized C16 effect, as defined at F026. Do not expose a general write API or reuse the patch-only transport. Preserve the original detailed feature-specific guards below. Test the actual request and selected native workflow, including stale/denied/unsupported/no-write and the exact existing feature oracle.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 23 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/dxFeatures.test.ts` | 5 |
| `typescript/test/host/diagnosticsHost.test.ts` | 2 |


### SIDX-01 — index consumer constraint

Selected scheduler key and registration rows, exact source revision. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F031 — `scheduler_events` (`all`, `daily`, `hourly`, `weekly`, `monthly`, `cron`)**

Existing status: PARTIAL. Existing source evidence: python/frappe_engine/registry/hooks.py: scheduler_events HookSpec.snippet and SCHEDULER_EVENT_CATALOG (all/daily/hourly/weekly/monthly/cron); python/lsp_server.py: _hooks_py_completion_items scheduler_event branch.

Gap to close (verify actual checkout): Generic scheduler dictionary snippet and all frequency completions exist; frequency-specific scaffold variants, especially nested cron shape, not implemented by that branch.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Generate scheduler frequency and cron examples based on supported registry.

Negative/edge cases: Long/maintenance frequency; invalid cron; duplicate key; preserve existing hooks.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use the same versioned HookSpec and direct scheduler_event cursor context. Generate frequency-specific list of dotted callable paths for all, daily, hourly, weekly, monthly and supported long frequencies; yearly/maintenance or any other names are admitted only when exact selected version/consumer evidence establishes them. No invented maintenance key or implicit fallback to daily. For cron the outer key is cron and its value is a dict of explicit cron expression -> list of callable paths, never a list under cron or a direct frequency named by the expression. Use a qualified simple illustrative expression (0 3 * * *) and explicit user review of schedule/timezone; no schedule activation or timing guarantee. For existing literal mapping insert a missing frequency, add distinct handler to existing list, or add new cron expression/handler at proven current nested role; never replace existing frequency or expression key, never register same job under competing schedules automatically. Frozen v15 sync identifies existing job by method; label duplicate callable across frequencies as review of conflicting intent, not guaranteed duplicate scheduling or a new diagnostic. Unknown grammar, dynamic alias, conflicting assignment or unsupported cron parser withholds qualified insertion/review. Invalid cron must not be offered as valid; exact installed parser qualification needed, no new FR-HK rule or independent cron grammar. Scheduler target example is zero-argument callable, existing VCP/P08 binder remains authoritative. F072 scaffold and F008 migrate/sync ownership stay separate. No run, enqueue, migrate, worker, job registration or scheduler action from generation.

**Source receipts:** SA05-01,02,07; P01-B1 F031; P08-A/B/C; P17/P20; A02 F039; F072 separate.

**Owner:** C19; collaborators C28 C06 C07 C16; existing resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 approved parent requirements; 19 planned scenario families. Exact fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Version-qualified scheduler frequency and nested cron templates. No new effect authority.

### Additional scoped integration paths

| Path | Required change |
|---|---|
| `python/lsp_server.py` | Narrow pure scaffold request dispatch for implemented feature only; no generic write/effect endpoint. |
| `typescript/src/extension.ts` | Pass current authorized session/client to existing C19 command, no unrelated registration. |
| `typescript/test/host/diagnosticsHost.test.ts` | Real native command/selection, current preview and guard/no-effect regression. |
| `python/tests/test_server.py` | Actual LSP read-only scaffold route, exact variant fixture and rejection test. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F031 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F031 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F031 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F031 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F031 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F031 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F031 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F031` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F032 -->

## 64 — I-F032: `override_whitelisted_methods`, `override_doctype_class`, & `extend_doctype_class`

Prerequisite: I-F031. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Template selection integration
Add the qualified variants of this feature to the existing `frappe-vscode.insertTemplate` selection route from F022; reuse the captured native insertion and escaping implementation. Do not register another general template command. Verify the selected variant is discoverable only for an eligible context and yields its exact fixture text/tab stops. Any additional guarded file creation or registration remains separate from snippet insertion.

### Existing command integration
Extend the existing C19 workflow and the closed `frappe/scaffolds/prepare` request with the `override-hook` variant: selected supported hook kind, exact source/target identity and ordered mixin selection; no automatic replacement. Resolve only source/app/schema identities through current shared lookups. The server returns a pure preview with captured revisions; revalidate before native insertion or a separately authorized C16 effect, as defined at F026. Do not expose a general write API or reuse the patch-only transport. Preserve the original detailed feature-specific guards below. Test the actual request and selected native workflow, including stale/denied/unsupported/no-write and the exact existing feature oracle.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 20 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/dxFeatures.test.ts` | 5 |
| `typescript/test/host/diagnosticsHost.test.ts` | 2 |


### SIDX-01 — index consumer constraint

Selected effective override/extend chain and version queries, no global merged hook map. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F032 — `override_whitelisted_methods`, `override_doctype_class`, & `extend_doctype_class`**

Existing status: COMPLETED. Existing source evidence: python/frappe_engine/registry/hooks.py: override_whitelisted_methods, override_doctype_class and extend_doctype_class HookSpec.snippet; python/lsp_server.py: _hooks_py_completion_items.

Gap to close (verify actual checkout): All three hook-context boilerplates exist, subject to version registry availability.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Generate override and extend hook templates only where supported by framework version.

Negative/edge cases: Unsupported extend hook; competing overrides; invalid mixin; no automatic migration.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Preserve scalar override_whitelisted_methods (original callable -> replacement) and override_doctype_class (DocType -> controller subclass) declarations, and extend_doctype_class (DocType -> ordered mixin list) only when exact framework support is qualified. Frozen v15 supports scalar override consumers with last effective entry, class target must be a Document subclass; registry marks extend since 16, not evidence that any installed v16 mixin is valid. Withhold extend on v15/unknown/clamped version; do not auto-convert existing override to extend. Reuse P08 resolved role, whitelist and invocation evidence, A02 forwarding; do not infer signature or access from text, force guest policy or create endpoint/class definitions. Explicit preview for adding nonconflicting key or distinct ordered mixin to a proven literal map, preserve existing entry order. Competing override in same map is review, no second key; cross-app conflict/winner only through verified membership/order and chain completeness per P08/VCP-05. Unknown or opaque contributions never become known absent. Invalid class/mixin or proven noncallable target rejects context-qualified choice; unresolved target may be editable generic draft only with explicit unknown indication, not registered or certified. Preserve supported ordered list declarations already present (do not flatten or replace); unknown version-specific winner remains unknown. No automatic class generation, import, MRO execution, controller swap, hook registration or migration. F021 remains blocked.

**Source receipts:** SA05-01,08,09; P01-B1 F032; P08-A/B/C; VCP-05/13/14; P17/P20; A02 F039/F040.

**Owner:** C19; collaborators C28 C06 C07 C16; existing resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 approved parent requirements; 16 planned scenario families. Exact fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Override and extend template version/role guards. No new effect authority.

### Additional scoped integration paths

| Path | Required change |
|---|---|
| `python/lsp_server.py` | Narrow pure scaffold request dispatch for implemented feature only; no generic write/effect endpoint. |
| `typescript/src/extension.ts` | Pass current authorized session/client to existing C19 command, no unrelated registration. |
| `typescript/test/host/diagnosticsHost.test.ts` | Real native command/selection, current preview and guard/no-effect regression. |
| `python/tests/test_server.py` | Actual LSP read-only scaffold route, exact variant fixture and rejection test. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F032 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F032 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F032 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F032 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F032 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F032 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F032 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F032` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F033 -->

## 65 — I-F033: `fixtures` export configuration

Prerequisite: I-F032. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Existing command integration
Extend the existing C19 workflow and the closed `frappe/scaffolds/prepare` request with the `fixture-hook` variant: selected indexed owner, typed reviewed literal filters and exact destination role; no export execution. Resolve only source/app/schema identities through current shared lookups. The server returns a pure preview with captured revisions; revalidate before native insertion or a separately authorized C16 effect, as defined at F026. Do not expose a general write API or reuse the patch-only transport. Preserve the original detailed feature-specific guards below. Test the actual request and selected native workflow, including stale/denied/unsupported/no-write and the exact existing feature oracle.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 27 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/dxFeatures.test.ts` | 5 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |


### SIDX-01 — index consumer constraint

Selected fixture registration/target rows; preserve explicit export boundary. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F033 — `fixtures` export configuration**

Existing status: COMPLETED. Existing source evidence: python/frappe_engine/registry/hooks.py: fixtures HookSpec.snippet; typescript/src/commands/scaffold_commands.ts: generateFixturesSnippetCommand; typescript/src/commands/scaffold_core.ts: buildFixturesSnippet; typescript/src/extension.ts: registered command.

Gap to close (verify actual checkout): Basic hook snippet plus filter snippet generator available. Export execution is separate and missing in F006.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Generate fixture config with field/filter placeholders and valid syntax.

Negative/edge cases: String/list/dict shapes; empty filters; duplicate entries; no export execution.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Preserve existing HookSpec and fixture generator native QuickPick, explicit copy route and current draft shapes. Select indexed DocTypes with provenance; deduplicate presentation only when same proven identity, preserve ambiguity across apps and existing source entries. Show actual ownership scope, filters and target preview, not guessed app membership. The legacy Custom module default and empty name-in list remain editable examples, not inferred ownership or export-ready filters. Explicitly distinguish cancel from accepted blank module; no inferred Custom Field/Property Setter additions merely from entering a module without selected target review. Use reviewed typed module/name/field/operator/value, literal escaping distinct from snippet escaping. Preserve string items, list of items and dict forms (dt/doctype, filters/or_filters); P11 truthy doctype before dt and supported OR-only behavior remain normative. Use a whole assignment only for proven absent hook; append selected reviewed item to existing exact literal list; same target different predicates may be intentional (review export path overlap); exact duplicate requested item is no-op/review, never delete/reorder originals. No automatic merge of dynamic lists/aliases; existing filters cannot be silently widened, replaced or inferred. Empty RHS in is a present predicate shape, not absent/empty filter collection; semantics version-dependent, no FR-FX-001 change. Empty/absent filters for sensitive four types retain VCP-25 review; unsupported shape/unknown ownership is incomplete. No claim of export safety merely from nonempty filter. Native insertion targets captured authorized hooks.py role; basename alone insufficient; explicit clipboard path outside eligible editor, never silent fallback following cancellation/failure. F006 owns explicit qualified export and changed-file review; F033 supplies source filter/ownership preview only. PX-25 missing path, unsupported Client Script, duplicate records, dirty tree, overwritten files/failure remain independent F006-side qualification and no execution/overwrite from F033. No import, migration, DB query, shell or file writes except permitted current-buffer insertion, no diagnostic action reuse or new effect authority.

**Source receipts:** SA05-02,03,04,10; P01-B1 F033; P11-B/C; VCP-25; P07/P08; P17/P20; RF-P02 PX-25; F006 separate.

**Owner:** C19; collaborators C28 C06 C07 C16; existing resource context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 10 approved parent requirements; 22 planned scenario families. Exact fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Fixture configuration snippet and export ownership boundary. No new effect authority.

### Additional scoped integration paths

| Path | Required change |
|---|---|
| `python/lsp_server.py` | Narrow pure scaffold request dispatch for implemented feature only; no generic write/effect endpoint. |
| `typescript/src/extension.ts` | Pass current authorized session/client to existing C19 command, no unrelated registration. |
| `typescript/test/host/diagnosticsHost.test.ts` | Real native command/selection, current preview and guard/no-effect regression. |
| `python/tests/test_server.py` | Actual LSP read-only scaffold route, exact variant fixture and rejection test. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F033 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F033 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F033 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F033 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F033 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F033 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F033 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F033` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F071 -->

## 66 — I-F071: Whitelisted API Pair

Prerequisite: I-F033. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Existing command integration
Extend the existing C19 workflow and the closed `frappe/scaffolds/prepare` request with the `api-pair` variant: same reviewed F026 callable/model plus explicit matching JS copy choice; copy only after verified source or qualified reuse, no JS file write. Resolve only source/app/schema identities through current shared lookups. The server returns a pure preview with captured revisions; revalidate before native insertion or a separately authorized C16 effect, as defined at F026. Do not expose a general write API or reuse the patch-only transport. Preserve the original detailed feature-specific guards below. Test the actual request and selected native workflow, including stale/denied/unsupported/no-write and the exact existing feature oracle.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 23 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/dxFeatures.test.ts` | 5 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |


### SIDX-01 — index consumer constraint

Selected endpoint and symbol signature facts; existing guarded source targets. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F071 — Whitelisted API Pair**

Existing status: PARTIAL. Existing source evidence: typescript/src/commands/scaffold_commands.ts: newWhitelistedApiCommand; scaffold_core.ts: buildWhitelistedApiStub; typescript/src/extension.ts: newWhitelistedApi.

Gap to close (verify actual checkout): Python method stub creation/insertion exists; clipboard fallback contains Python stub, not matching typed JS client snippet. No paired generation.

Approved scope: Preserve existing behavior; remaining gaps deferred.

Required result: Generate matched Python endpoint and JS invocation with preview and version-qualified roles.

Negative/edge cases: Existing method; name clash; unsafe guest exposure; partial file write; stale buffer.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse the existing newWhitelistedApi command and F026 stub/template ownership; F071 adds the matching JS clipboard artifact, not a second endpoint builder. Choose unique app/package/module and exact Python function identity from current facts; validate identifier/keyword and static dotted path, import binding, insertion scope and actual version roles. The selected callable path, parameters and return contract are one shared reviewed preview model. The fixture reuses the authenticated F026 name:str -> dict example with a specifically selected ToDo read permission check; do not silently attach unrelated ToDo permission to a different resource. Type only the reviewed generated contract, not an arbitrary existing endpoint's inferred runtime output. Show typed JSDoc args and result, with explicit distinct `frappe.call` response.message and `frappe.xcall` direct resolved message; async context/response shape only if qualified, use callback variant otherwise. Do not declare every server return always present or turn annotations into validation. Missing/failed response remains error/unknown, not a successful typed value. Original workflow creates/inserts Python and copies matched JS to clipboard; no automatic JS file creation. Existing exact compatible endpoint may be selected for reviewed copy-only reuse without duplicate definition; incompatible signature/access/ambiguous import or conflict blocks creation/certified pairing. Unknown callable scope or stale capture invalidates pair. Authenticated-only default, permission/argument validation remain developer obligations and approved security diagnostics; guest stub is a reviewed editable draft, not certified safe; no executable paired creation for unsafe exposure. Explicit pair confirmation includes source edit and exact clipboard contents; copy only after verified source edit or explicit qualified reuse, report separate clipboard failure/unknown, never recopy or recreate automatically. If user cancels after source dispatch, retain/report actual effect. Do not trigger generated endpoint, evaluate decorators, register routes, invoke live site or grant permissions. F080 endpoint workbench remains separate.

**Source receipts:** A06-AUTH01–03; SA04-01/02/04; S04/07/09/10; A03 F023; A04 F026; A02 F040; RF-P02 C042 (support only).

**Owner:** C19; collaborators C28 C06 C07 C16; budget context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 original parent records; 19 planned scenario families. Synthetic fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Matched authenticated endpoint and typed clipboard invocation. No new effect authority.

### Common feature-group implementation constraints

#### Shared safety boundary

Use existing C19/C28 pure preview and native command workflow; shared C06/C07 schema, symbol and registry facts, C16 guarded host effect ownership. Capture selected Bench/session/app, effective version, authorized canonical parent, target URI/identity, exact buffer instance/version or disk bytes, negative symbol/dependency observations and proposed content. Reject ambiguous identity, stale scope, untrusted/out-of-root or symlink target, unknown parent, unsupported write capability, collision and denied dependency. Literal and snippet escaping remain distinct; preview exact additions and retained content before explicit confirmation. Recheck at application, not merely preview; existing file edits require qualified compare-and-apply, new file requires qualified exclusive create and authorized existing parent. No raw check-then-write, automatic directory tree, overwrite, force-save, rollback by rewrite, auto retry or implicit clipboard fallback. Multiple targets: only when all guards and observed per-target outcome handling are qualified; no atomicity claim. Cancellation before dispatch has no effects; after dispatch reconcile actual applied/not-applied/partial/unknown/cancelled/failed status and affected targets, retain unrelated user changes, invalidate/refresh normally. Use P17/P20/CRC safeguards without repurposing sealed independent-patch-scaffold or diagnostic ActionPlan/finding IDs; no new transport, path permission or action provider. No site/network/DB/API invocation, enqueue, migration or scheduler activation from preview or ordinary generation. Actual authorized native generation in F073 is a separate effect under existing C16 admission. RF-P02-DOC-01 applies; do not publish unverified behavior. F021 remains blocked.


### Additional scoped integration paths

| Path | Required change |
|---|---|
| `python/lsp_server.py` | Narrow pure scaffold request dispatch for implemented feature only; no generic write/effect endpoint. |
| `typescript/src/extension.ts` | Pass current authorized session/client to existing C19 command, no unrelated registration. |
| `typescript/test/host/diagnosticsHost.test.ts` | Real native command/selection, current preview and guard/no-effect regression. |
| `python/tests/test_server.py` | Actual LSP read-only scaffold route, exact variant fixture and rejection test. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F071 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F071 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F071 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F071 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F071 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F071 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F071 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F071` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F072 -->

## 67 — I-F072: Scheduler Job Helper

Prerequisite: I-F071. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Existing command integration
Extend the existing C19 workflow and the closed `frappe/scaffolds/prepare` request with the `scheduled-handler` variant: exact app/handler identity, qualified frequency/queue and optional reviewed cron, handler and hook diff; both target guards before dispatch, report partial and never run job. Resolve only source/app/schema identities through current shared lookups. The server returns a pure preview with captured revisions; revalidate before native insertion or a separately authorized C16 effect, as defined at F026. Do not expose a general write API or reuse the patch-only transport. Preserve the original detailed feature-specific guards below. Test the actual request and selected native workflow, including stale/denied/unsupported/no-write and the exact existing feature oracle.

Contribute `frappe-vscode.newScheduledJob` in `package.json` with title **Create Scheduled Job**, register it once through the existing `registerCommand` and subscriptions in `extension.ts`, add one discoverable entry in the existing Frappe Quick Menu. Open the existing C19 reviewed scheduler workflow, not the generic insert-template action; never enqueue or execute. Withhold on missing selected context/capability; no new panel or duplicate resolver. Native-host tests verify registration, actual invocation, exact preview, cancellation and no effects on rejected/stale requests.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 24 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/dxFeatures.test.ts` | 4 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |


### SIDX-01 — index consumer constraint

Selected hook/job module and callable lookup; exact guarded additive registration. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F072 — Scheduler Job Helper**

Existing status: PENDING. Existing source evidence: typescript/src/commands/scaffold_commands.ts: newWhitelistedApiCommand supports enqueue snippet, not scheduler registration; python/lsp_server.py: scheduler completion.

Gap to close (verify actual checkout): No create-handler plus hooks.py scheduler_events update workflow.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Generate job helper and scheduler registration with explicit queue/frequency.

Negative/edge cases: Invalid cron; duplicate job; unknown queue; no job scheduled by generation.

**Implementation contract — apply this exact approved behavior to the existing owners:**

Reuse F031 literal registration planner and versioned HookSpec, F026 existing enqueue guidance only as reference, no new hook parser. Choose exact current app/module and legal unique zero-argument scheduled handler, explicit frequency and queue. Resolve only actual version-qualified frequency-to-queue policy; `_long` variants and supported default/long or cron scheduling are not universally interchangeable, queue enum alone proves no scheduler mapping. Preview resolved queue/frequency and timezone caveat; unknown queue, unsupported combination or unresolved policy withholds executable plan. Never put a fabricated `queue` key into scheduler_events, convert cron to a direct frequency or silently switch queue; a custom queue route is not qualified by this plan unless native version-specific scheduler supports it. Cron uses nested literal map and existing qualified cron parser, no new diagnostic rule; malformed expression withholds plan. Generate new handler stub (editable no-op) or explicitly selected compatible existing handler, and exact additive registration in proven literal hooks.py. Preserve comments, ordering and other frequencies; matching existing registration is no-op/review (do not duplicate); same method in different bucket, opaque contributions, ambiguous package, collision or incompatible existing callable block automatic merge. Frozen v15 sync locates job by method; never claim duplicate job runtime or scheduler activation merely from source. For a two-target operation show handler plus hook diff; require both guards and reliable observed outcomes before dispatch; separate create vs edit, missing parent rejects. Verified partial creation or registration error leaves actual state explicitly reported, no rollback/delete or hidden retry; refresh current source via shared services. The generated handler is never called, queued, imported, migrated, synchronized or activated by generation. F008/F010 and runtime Bench owners retain all effect/queue/registration qualification. No live site switch redirect.

**Source receipts:** A06-AUTH01–03/05; SA05-01/02/07; T07; A05 F031; P08/VCP; RF-P02 C020/C022 support only.

**Owner:** C19; collaborators C28 C06 C07 C16; budget context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 9 original parent records; 19 planned scenario families. Synthetic fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Guarded job handler and scheduler source registration. No new effect authority.

### Additional scoped integration paths

| Path | Required change |
|---|---|
| `package.json` | Contribute/register only frappe-vscode.newScheduledJob and its Quick Menu entry; preserve unrelated commands. |
| `typescript/src/extension.ts` | Contribute/register only frappe-vscode.newScheduledJob and its Quick Menu entry; preserve unrelated commands. |
| `python/lsp_server.py` | Narrow pure scaffold request dispatch for implemented feature only; no generic write/effect endpoint. |
| `typescript/src/extension.ts` | Pass current authorized session/client to existing C19 command, no unrelated registration. |
| `typescript/test/host/diagnosticsHost.test.ts` | Real native command/selection, current preview and guard/no-effect regression. |
| `python/tests/test_server.py` | Actual LSP read-only scaffold route, exact variant fixture and rejection test. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F072 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F072 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F072 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F072 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F072 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F072 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F072 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F072` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-F073 -->

## 68 — I-F073: TypeScript Interface Generator

Prerequisite: I-F072. Components: C19 C28 C06 C07 C16.  Resource budgets: B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30.

### Existing command integration
Extend the existing C19 workflow and the closed `frappe/scaffolds/prepare` request with the `typescript-declaration` variant: selected schema identity, qualified output and alias/nullability choices; bounded deterministic preview and separately selected authorized output; no overwrite. Resolve only source/app/schema identities through current shared lookups. The server returns a pure preview with captured revisions; revalidate before native insertion or a separately authorized C16 effect, as defined at F026. Do not expose a general write API or reuse the patch-only transport. Preserve the original detailed feature-specific guards below. Test the actual request and selected native workflow, including stale/denied/unsupported/no-write and the exact existing feature oracle.

Contribute `frappe-vscode.generateTypeScriptInterface` in `package.json` with title **Generate TypeScript Interface**, register it once through the existing `registerCommand` and subscriptions in `extension.ts`, add one discoverable entry in the existing Frappe Quick Menu. Open the existing C19 selected-schema preview/export workflow. Include the read-only native Python drift option within the same qualified developer workflow; native regeneration remains explicit separately qualified. Withhold on missing selected context/capability; no new panel or duplicate resolver. Native-host tests verify registration, actual invocation, exact preview, cancellation and no effects on rejected/stale requests.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/test_scaffold_plans.py` | 31 |
| `python/tests/test_server.py` | 1 |
| `typescript/test/dxFeatures.test.ts` | 5 |
| `typescript/test/host/diagnosticsHost.test.ts` | 1 |


### SIDX-01 — index consumer constraint

Selected effective schema and required linked type data; deterministic declaration output, no all-schema cache. All existing feature behavior, UI acceptance, guard and path ceilings remain; no additional feature scope.

**Feature F073 — TypeScript Interface Generator**

Existing status: PENDING. Existing source evidence: python/frappe_engine/schema_merger.py: effective schemas; package.json and typescript/src/extension.ts: no interface export command.

Gap to close (verify actual checkout): No .d.ts generator, type mapping or output path workflow.

Approved scope: Deferred — no implementation in diagnostics scope.

Required result: Generate deterministic TypeScript interface from supported schema including child/nullable/Select fields. Additive r0.1.1 requirements: RF-P02-C029: Inspect native generated Python type blocks against qualified schema, show drift and navigate field; generate TypeScript interfaces through F073 with deterministic child/nullable/Select handling. Native Python generation only explicitly requested and version-qualified; do not alter unrelated developer code or add diagnostic rules.

Negative/edge cases: Dynamic Link, unknown type, duplicate symbols, Unicode, existing file and stale revision. Additional explicit edge/negative acceptance: RF-P02-C029: Unknown schema, custom developer code, unsupported generator or stale overlay → No overwrite or unqualified drift/diagnostic claim

**Implementation contract — apply this exact approved behavior to the existing owners:**

Use the selected effective schema and exact provenance/coverage/registry generation from existing schema services, not a second index, schema crawler or native type generator. Export `.d.ts` for Desk JSDoc or external frontend consumption, no framework dependency/import or runtime code. Proposed representation: a generic partial document projection, not proof of complete runtime serialization or permission. All properties optional because payload presence is not guaranteed by DocField reqd; preserve required metadata in preview, use `| null` when value may be null or nullability not proven absent. Type choices require qualified serialized representation; Data/text/Link/Dynamic Link identifiers string, Dynamic Link follows proven selector for provenance only (no guessed target object or union), numeric fields number only where qualified, Check 0|1 only where qualified, dates string only where qualified, Table/Table MultiSelect resolved row interface arrays where shape qualified. Select uses exact literal options from supported parser, including proven empty value and Unicode/quotes/escapes, no trimming or invented values; unknown choices use string only if value shape known and label incomplete; unsupported/unqualified field type uses unknown, not any. Layout fields excluded from value projection; include standard fields only if current schema/registry proves the role. Reuse source field order; order emitted declarations by canonical identity, preserve exact field keys as JSON-escaped string property names; choose deterministic valid symbol names from selected qualified identities, explicit distinct alias choices if normalization collides or names cannot be represented, reject duplicate field keys/ambiguous owners. One declaration per reachable proven row schema identity, finite visited graph, recursive references permitted if qualified; unknown child/coverage yields incomplete preview (unknown[] only if array shape proven), no false complete export, no unreviewed partial truncation or new limit. Explicit preview labels incomplete/unknown and shows field source mapping; no final qualified write on incomplete schema, collision, stale overlay or unsupported required type contract. Same source+choices produce byte-identical UTF-8 LF output without timestamps, absolute paths or secrets; use existing explicit output target and exclusive creation, existing output even identical is preview/copy only until separately reviewed current-buffer edit is qualified; never automatic overwrite. Native Python inspection is read-only against recognized version-owned generated block and independently qualified native expected types; use actual version generator contract, not TS mapping or custom reconstruction. Compare missing/stale/type-changed fields, nullable/Select/child references only where provable, navigate exact field/source spans through F019/F041. Ignore developer annotations outside owned block; malformed/multiple/unrecognized markers, unknown schema, stale overlay or unsupported generator produce unknown, not drift/diagnostic. Native regeneration only separately requested and actual native version/host effect scope qualified, with reviewed block-only effects and protection of unrelated code; if native command can rewrite unrelated source or cannot enforce exact targets/guards, withhold and provide guidance. No auto-regeneration, new rule, custom duplicate native generator, class import/eval or permission claim.

**Source receipts:** A06-AUTH01/04/06; E44; A01 F019; RF-P02 NF-06, C029; P07/P19/P20/CRC; F041 navigation.

**Owner:** C19; collaborators C28 C06 C07 C16; budget context B02 B03 B05 B06 B07 B14 B15 B16 B19 B25 B26 B27 B28 B29 B30; Technical verification requirements G02 G04 G07 G08 G09 G13 G14 G16 G17.

**Acceptance:** 12 original parent records; 24 planned scenario families. Synthetic fixtures and oracles.


Implementation order: inspect the cited existing owner and actual callers; reuse the completed shared service. Implement the missing behavior and tests under the scoped paths only. Preserve verified existing behavior. For each exact concrete fixture, assert its expected output/effect and all linked parent obligations; do not rely on command exit or a mock alone to prove actual capability.

### Implementation requirements

Documentation: docs/snippets-and-scaffolding.md; developer-docs/snippets-and-scaffolding.md.

**Exit:** All exact parent scenarios and qualification gates; retain existing verified behavior. Deterministic declaration projection and native Python type drift. No new effect authority.

### Additional scoped integration paths

| Path | Required change |
|---|---|
| `package.json` | Contribute/register only frappe-vscode.generateTypeScriptInterface and its Quick Menu entry; preserve unrelated commands. |
| `typescript/src/extension.ts` | Contribute/register only frappe-vscode.generateTypeScriptInterface and its Quick Menu entry; preserve unrelated commands. |
| `python/lsp_server.py` | Narrow pure scaffold request dispatch for implemented feature only; no generic write/effect endpoint. |
| `typescript/src/extension.ts` | Pass current authorized session/client to existing C19 command, no unrelated registration. |
| `typescript/test/host/diagnosticsHost.test.ts` | Real native command/selection, current preview and guard/no-effect regression. |
| `python/tests/test_server.py` | Actual LSP read-only scaffold route, exact variant fixture and rejection test. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| typescript/src/commands/scaffold_commands.ts | scoped MODIFY / retain if already sufficient | C19 | F073 only: C19 explicit selection, guarded plan invocation and native insertion only. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/src/commands/scaffold_core.ts | scoped MODIFY / retain if already sufficient | C19 | F073 only: C19 typed template/plan presentation for this feature, not new semantic resolver. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/frappe_engine/scaffold_plans.py | conditional CREATE or reuse existing owner | C28 | F073 only: C28 pure plan, exact current-source preconditions and reviewed transformation; no file writes. Exact approved contract controls; preserve all unrelated behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_scaffold_plans.py | conditional CREATE or reuse existing owner | VERIFY | F073 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| typescript/test/dxFeatures.test.ts | scoped MODIFY / retain if already sufficient | VERIFY | F073 exact assigned scenario families and existing regression assertions; no unrelated test rewrite. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F073 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | DOC-01 verified F073 topic/anchors only; link shared guides; publish only qualified behavior. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-F073` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


## Blocked F021 — no implementation authority

Original method inventory unavailable; no inferred method list, no action. Retain both blocked parent obligations and their four routes.

**Exact approved requirement:** Recover original methods specification and verify supported role/signature against actual version-pinned registry before declaring complete.

**Exact approved negative/edge cases:** Source still missing; API version mismatch; ambiguous forwarding; do not invent a replacement or block approved diagnostics.

Only an owner-supplied original `intellisense_methods_spec.md` with provenance, exact revision and immutable digest may reopen this requirement through separate bounded authorization. Preserve each supplied method identity, language, source role, overload/argument kinds, version range and actual forwarding; do not synthesize missing entries from the extension registry or reference docs. A later reconciliation must compare that recovered inventory against installed qualified exports, positive/negative/unknown roles, and the existing acceptance IDs below. Neither one verified method nor the independently qualified diagnostics releases closes F021. No claim of completeness, no placeholder inventory and no new checkpoint. 

### Acceptance tests

Execute tests assigned to `I-F073` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.


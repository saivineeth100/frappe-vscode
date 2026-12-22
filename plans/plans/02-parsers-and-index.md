# Plan 02 — Shared parsers, facts and index projections

**Storage invariant:** Use the SQLite-backed capture/query design in Plan 03 after WP-04-A; no resident workspace mirror or legacy fallback.


<!-- task WP-02 -->

## 03 — WP-02: Shared parsers, facts, lookup ports and fixture inputs

Prerequisite: WP-01. Components: C04 C05 C06 C07 C08 C14.  Resource budgets: B02 B03 B05 B25 B26 B27 B28.

### Qualification requirements

**Registry and capture qualification.** Keep requested target version, observed installed version, resolved registry major, clamped/unknown status, registry identity, exact app membership/order and source proof separate in existing facts/lookup contracts. Reference `registry/resolver.py` can clamp to a nearest major and choose the latest supported registry for an unspecified target; that is editor catalogue behavior, not evidence of an installed API, hook, export or forwarding adapter. For version-dependent diagnostic predicates and executable action availability, demand the exact applicable version/export/role/caller proof. Unknown, clamped, unsupported or incomplete catalogue/dispatch evidence stays incomplete/unknown; do not infer absence or replacement compatibility. Preserve independently established structural facts and original conservative editor contracts. No new registry or fallback. R01–R05 and VCP-12/14/17/20 proof groups remain open; do not implement future rules or providers here.


### Native parser dependency and startup wiring

The reference `python/requirements.in` contains pygls, packaging and Parso but no Tree-sitter pair. `python/lsp_server.py::_bootstrap_libs` and `python/mcp_stdio.py::_bootstrap_paths` currently import `frappe_engine` after the pure-library path setup. The new parser must be available before those imports can construct JS services. Keep `python/lsp_common/native_bundle.py::configure_native_bundle` the only installed native bootstrap. Use the exact P22 manifest/ABI contract in Plan 06; move the bootstrap creation and narrow entrypoint calls to this task. Use one parser factory and verified module origin for all index/editor/MCP consumers. No parser subprocess, duplicate scanner, auto-install at startup or next-minor fallback.

Local verification: install the exact declared test/development pair, prove actual Language capsule and Parser construction, parse valid JS, malformed JS and astral/CRLF source, then assert shared preparation and source spans. A deliberately missing/wrong version or grammar ABI yields typed unavailable, not false syntax/clean results. Use the same factory when exercising the staged installed-layout bootstrap; exact all-target wheel staging, manifest verification and actual installed-host tests remain WP-07. The existing package pins and support matrix are unchanged.

For subprocess tests before release, use the same planned `build/package_native.py` and `native_bundle.py` owners, not a second loader: create a temporary staged development tree with the verified current-interpreter wheel pair, dist-info and current-cell manifest. Mark it development-only; the test launcher supplies that explicit staging root, while normal installed LSP/stdio always use the immutable installed release manifest. Validate the same file hashes, exact versions, module origins and grammar ABI before imports. A release build refuses a development-only or incomplete target manifest. The local development test lock contains the exact pair, not an unpinned runtime dependency. The full target wheel manifest, reproducibility and installed-host certification remain WP-07.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_facts_hooks.py` | 14 |
| `python/tests/diagnostics/test_facts_javascript.py` | 16 |
| `python/tests/diagnostics/test_facts_json.py` | 15 |
| `python/tests/diagnostics/test_facts_patches.py` | 8 |
| `python/tests/diagnostics/test_facts_python.py` | 18 |
| `python/tests/diagnostics/test_facts_translations.py` | 11 |
| `python/tests/test_bench_engine.py` | 3 |
| `python/tests/test_mcp_server.py` | 4 |
| `python/tests/test_registry_python_tree_and_hooks.py` | 2 |
| `python/tests/test_server.py` | 1 |
| `python/tests/test_static_analysis.py` | 2 |


### SIDX-01 — pure normalized contribution producers

Produce all required CRC-projected fields per authorized source, with stable per-source ordinals and exact provenance; emit relational keys for modules, symbols, endpoints, bindings, DocTypes/fields, customizations, reports, assets, hooks/wrappers/callers, patch entries and references. Preserve ordered source facts, role/coverage, signature/forwarding and version rules. No field removed before original conditional equivalence. Factor bounded pure producers from current `_parse_file_payload`, `_symbols_from_py_summary`, `FileHooks` and `changed_doctypes`; do not introduce second parsers, production SQL reader or durable legacy compatibility. Design normalized query projections against isolated fixtures; use actual register of consumers in `tracking/sqlite-index-consumers.csv`. At WP-04-A migrate all current consumers together. Search uses exact casefold and original ordering; unknown/re-export/partial semantics unchanged. See exact schema in WP-04-A within Plan 03. WP-02 existing fact tests prove per-source roundtrip and no duplicate preparation; SIDX cutover tests are later, not prerequisite actual runtime proof here.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/frappe_engine/diagnostics/context.py` | C08 | Prepare pure query fact ports and capture-neutral lookup interfaces; no new SQL owner. |

Build one shared request-local fact preparation path rather than a diagnostics parser for each rule. Start with captured source and memoized provider access; prepare Python CST/AST recovery, lexical bindings, ordered arguments and strict spans; qualify native JavaScript parser and produce structural calls, bindings and ordered object members; implement strict positional JSON with reversible decoded-to-raw spans and embedded source mappings. Reuse schema, symbol, version registry and hook provenance lookup owners and typed absence/currentness; never execute source or guess opaque lookup. Keep one ordered patch parser with phase, suffix, comments and inline execute distinctions. Produce translation/message/format facts from qualified roles rather than regex scans. Establish compact immutable contributions and consumer equivalence; retain all conditional fields until the CRC proof. Finally build the fixture/manifest traceability inputs. Implement one coherent bounded subtask defined below; source-ready vs partial is explicit. No rule detectors or persistence cutover in this checkpoint.

### Regression suites (run after all referenced implementations exist)

```bash
python -m pytest python/tests/diagnostics/test_facts_hooks.py python/tests/diagnostics/test_facts_javascript.py python/tests/diagnostics/test_facts_json.py python/tests/diagnostics/test_facts_patches.py python/tests/diagnostics/test_facts_python.py python/tests/diagnostics/test_facts_translations.py python/tests/test_bench_engine.py python/tests/test_registry_python_tree_and_hooks.py python/tests/test_semantic_tokens.py python/tests/test_static_analysis.py python/tests/test_versioned_registry.py
```


### Implementation requirements

Documentation is verified at WP-07.

**Completion criteria:** Prepared sources shared across semantic/diagnostic consumers; projection parity before retirement, ordered hook/patch and variable RHS, no independent MCP parser dictionaries; A03 hook membership independent of order.

### Implementation scope

Reuse existing analysis and registry; exact native JS, strict JSON/embedded mapping, static hook facts, grammar and signatures. No parallel parser or new aliases; include source fixtures byte-identically and manifest test builders. Resolve A03 before finalizing HookChainLookup; unaffected facts can proceed.

1. Inspect existing symbols, consumer usages and tests in actual checkout. Preserve unrelated existing changes.
2. Select a small coherent slice; compare scope to exact allowlist below. Use existing components and preserve all other responsibilities. Implement real behavior with meaningful docstrings and comments.
3. Add corresponding positive, negative, incomplete and regression assertions from owning acceptance tables; no empty stubs or placeholder tests.
4. Run the targeted tests locally and check actual assertions and results.
5. Check the changes and test results; record remaining failures or unavailable prerequisites and continue with independent work.


### Additional regression suites (run once their nodes exist)

```bash
python -m pytest python/tests/diagnostics/test_facts_hooks.py python/tests/diagnostics/test_facts_javascript.py python/tests/diagnostics/test_facts_json.py python/tests/diagnostics/test_facts_patches.py python/tests/diagnostics/test_facts_python.py python/tests/diagnostics/test_facts_translations.py python/tests/test_bench_engine.py python/tests/test_registry_python_tree_and_hooks.py python/tests/test_semantic_tokens.py python/tests/test_static_analysis.py python/tests/test_versioned_registry.py
```


### Implementation steps

#### 1. What the agent is building

Frappe assistance already has a static Python analyzer, a JavaScript scanner, a versioned API catalogue, schema merging, hook evaluation, indexed symbol resolution and a shared Bench index. The new diagnostic engine needs reliable evidence from those same components, rather than its own version of each parser or lookup. WP-02 prepares the shared language and metadata layer. A later diagnostic rule should be able to ask: which exact call is this, what was its lexical binding at the point of use, what arguments were supplied, which function owns it, which DocType and field are known, which metadata inputs established that knowledge, and where are the exact characters in the captured source? It must not need to parse the file, execute Frappe code, guess a field or re-open the workspace on its own.

At the end of this package, prepared source/fact providers can supply trustworthy structure to the runner in WP-03 and the thirteen rule packages; they also preserve the existing editor/index/MCP projections. The package does **not** produce diagnostics, decide severity, choose quick fixes, publish results, change transport APIs, introduce new feature semantics or persist a second index. In particular, the retention amendment requires compact contribution producers and parity proofs **before** the atomic durable storage cutover in WP-04-A; it does not authorize a mixed persistent schema or early diagnostic endpoint replacement.

##### 1.1 Read the controlling sources in this order

The exact WP-02 path ceiling, interface definitions and acceptance assertions are contained in this checkpoint. Original authority paths in traceability rows identify provenance only; no external planning archive is required. The current VCP/CRC contracts and SIDX-01 storage cutover bind execution. Do not use the old scanner, old set-returning patch lookup, old compatibility behavior or abandoned snapshots as competing authority.

Reference repository: `frappe-vscode-main(2).zip`, SHA-256 `1ff8c3051a00a90ba0b26f9f58dcc977d95965f213865654b275ad5e245525ea`. Approved baseline ZIP SHA-256 `a978b9af8a1fffba747cc64172a380594d61ffed7ae6bc7aad2c123e30e31462`. The source observations below were inspected from that reference, not the current assigned checkout. If the actual checkout already implements part of this behavior, verify and reuse it; do not re-create it. Record the tree/dirty paths, current signatures and actual callers only for the selected slice. If WP-01 dependencies or WP-00 feasibility receipts are missing, stop the affected slice; do not use this guide as proof they passed.

##### 1.2 Component interaction

```mermaid
flowchart TD
    Capture["Authorized captured source and pinned metadata"] --> Context["Request-local AnalysisContext"]
    Context --> Map["SourceMap: exact code-point spans"]
    Context --> Memo["Typed capability memo"]
    Memo --> PY["PythonSource + Parso shared analysis"]
    Memo --> JS["JSScan + Tree-sitter shared analysis"]
    Memo --> JSON["Strict positional JSON facts"]
    JSON --> Embedded["Eligible embedded expression units"]
    Embedded --> JS
    Memo --> Patch["Shared ordered patches grammar"]
    PY --> Hook["Existing static hook evaluator and provenance"]
    PY --> Trans["Translation and format facts"]
    JS --> Trans
    Context --> Ports["Captured AnalysisLookups"]
    Ports --> Index["Bench snapshot / schema / symbols / hook metadata"]
    Index --> Obs["Actual typed dependency observations"]
    PY --> Projection["Existing editor/index projections"]
    JS --> Projection
    Hook --> Projection
    Patch --> Projection
    Memo --> Runner["Later WP-03 validation service"]
    Obs --> Runner
```

The arrows describe data use, not a new module dependency graph. Lower shared modules (`python_source`, `parso_analyzer`, `js_analyzer`, `patches`, `registry`, index and schema services) must not import the diagnostic package. Only adapters normalize to `NodeRef`/`SourceSpan`. The existing C04/C05/C06/C07/C08/C14 ownership, RF-P03 dependencies, P03 capture and P19 currentness contracts remain unchanged.

##### 1.3 Bounded execution order within this checkpoint

| Guide section | Outcome | Depends on | Do not start until |
|---|---|---|---|
| 2 / WP-02.a | Request-local fact context, status, common fixture setup | WP-01 | Source/observation contracts present |
| 3 / WP-02.b | Python shared structural and lexical facts | a | Grammar and span prerequisites established |
| 4 / WP-02.c | Native JS bootstrap and one structural analyzer | a, WP-00 | Selected native cell qualified for development |
| 5 / WP-02.d | Strict JSON and reversible embedded JS mapping | b/c as applicable | Exact shared JS parser available for embedded work |
| 6 / WP-02.e | Schema/symbol/registry ports, hook provenance and symbolic binding | b, c, d | A03 resolved before final chain claims |
| 7 / WP-02.f | Single patches parser and captured registration lookup | b, e | Version-dependent cases explicitly qualified or unknown |
| 8 / WP-02.g | Translation/format/message facts | b, c, d, e | Decoded mappings and binding provenance available |
| 9 / WP-02.h | Compact contribution producers and consumer parity | preceding shared facts | Retirement and storage gates respected |
| 10 / WP-02.i | Exact fixture corpus, traceability, integrated handoff | relevant preceding work | Real tests mapped; no fabricated passes |

These are proposed execution slices within the already-approved WP-02 ceiling; shared paths may appear in several slices for different responsibilities. Admit the smallest exact subset before modifying it. If a section cannot be completed within the inherited scope, report the specific missing path/contract and seek targeted approval. Do not silently expand it or remove required functionality to fit the ceiling. the exact in-plan contract and acceptance sections contains every original and CRC allocation row, including repetitions with distinct responsibilities. No files are granted merely by their appearance in a diagram or test reference.

#### 2. WP-02.a — Shared fact context, memoization and capture boundaries

##### Existing code and reason for change

`PythonSource` in `python/frappe_engine/python_source.py:269–340` already stores a lazily constructed tree, syntax errors, bindings, and a lock; `JSScan` in `js_analyzer.py:266–283,724–760` shares a scan through `use_js_scan`, an eight-entry cache and `scan_js`. `BenchSnapshot` (`models.py:222–283`) exposes schema, module, symbol and report lookups. Existing editor services often ask the engine for current state at call time; diagnostic evaluation needs a single pinned revision and its actual observations. Do not change the source/transport foundations just implemented in WP-01. Extend the shared capture/fact port in `diagnostics/context.py`; place diagnostic fact adapters in `diagnostics/facts/`. The source map and neutral model definitions belong to WP-01. If missing or incompatible, reopen that bounded task rather than edit unadmitted paths here.

##### Build the capability dispatcher, not a rule runner

Use the exact closed fact statuses and issue vocabulary in the exact in-plan contract and acceptance sections (P04 §§3–5). The dispatcher receives already-authorized captured text, identity, role, registry and a cancellation token. It must not perform arbitrary disk or live DB reads, infer language from snippet content, instantiate an engine for each provider or look at mutable global settings. `SOURCE_MAP` is the same `SourceMap` object for the capture. `PYTHON`, `JAVASCRIPT`, `JSON`, `PATCHES` have separate roles; `EMBEDDED_JS` consumes JSON plus the shared JS parser; `HOOKS` consumes PYTHON and the one existing evaluator; `TRANSLATIONS` selects the applicable structural provider; `COMMENTS` is the actual parser's comment trivia (strict JSON gives an empty complete tuple).

Implementation steps:

1. At context construction capture the exact provider dependencies and check the declared DAG has no cycle. For a request, distinguish unsupported input and inapplicable domain from provider failure. For example, hooks capability for `a.py` with a variable named `doc_events` is NOT_APPLICABLE absent verified hook role. A pathless `patches` snippet yields grammar facts but app-specific registration remains unknown. Denied input never reaches any parser.
2. On `facts.get(key)`, check cancellation/currentness according to WP-01/P03 before starting. Look up the request-local memo, including a previously memoized PARTIAL or failed result. Track in-progress keys to isolate illegal recursive entry; do not wait on another request or create an unbounded future graph. Resolve prerequisites once. Carry only independent, proven facts from a partial prerequisite, never assume a missing result is clean.
3. Construct immutable tuple records, map from parser-native coordinates once, and record actual typed lookup observations atomically. Reusing a lookup memo entry must replay its observations to the currently active collector; duplicate identical observations merge, contradictory ones mark the capture stale. Never compute a dependency signature after switching to a newer view. Exact issue reasons and statuses must survive projection. No traceback or protected path in exported issues.
4. Keep parser structures alive only through the owned prepared revision/request. On context disposal release references and restore nested dependency collector state even if a visitor throws or cancellation occurs. Do not terminate native parser threads forcibly; the worker/lease remains active until actual exit. Stale/canceled requests are P03 terminal outcomes, not fake empty fact sets.

```mermaid
sequenceDiagram
    participant R as Request
    participant F as Fact memo
    participant P as Shared parser
    participant L as Captured lookup
    R->>F: Get capability in pinned capture
    F->>F: Check domain and cancellation
    alt Already computed
        F-->>R: Same immutable FactResult
    else First request
        F->>P: Acquire exact prepared revision
        P-->>F: Shared tree and coverage
        F->>L: Resolve referenced identity
        L-->>F: Value with actual observation
        F->>F: Freeze facts and memoize
        F-->>R: Result with explicit coverage
    end
    R->>F: Dispose capture
    F->>F: Release request-local references
```

**Worked oracle.** A recovered file with a valid top-level function and a malformed sibling yields PARTIAL Python facts. A second request-local lookup returns the same result and parse count remains one; a complete JSON file in a different capture is unaffected. A canceled request returns a canceled outcome, not `COMPLETE, ()`. A registry-only change at the same compatible grammar/revision reuses syntax but re-evaluates version-dependent roles. For comments, `#` inside a Python string and `//` inside a JS string are not comments, and JSON has no host comments. No rule decides suppressions in this section.

**Test ownership.** Build thin shared test fixtures in the two permitted conftest files, using real capture and lookup factories when available. `test_fact_dag_rejects_cycles`, `test_provider_memoizes_partial_and_failure`, `test_independent_provider_survives_failure`, `test_fact_lookup_cancellation_releases_context`, `test_snippet_path_role_is_not_inferred`, `test_same_capture_reuses_prepared_source` are the existing P04 service-level requirements. The WP-02 path ceiling does not include `test_service.py`; record those service tests for WP-03, and assert the applicable provider behavior now in the admitted fact tests. Do not claim later service integration completed. Tests with fake exception and injected cancellation must verify call counts, actual disposal, unaffected providers, and absence of any unauthorized read.

**Exit:** closed provider DAG implemented in scope; one memo value per key; exact capture/role and uncertainty semantics; no rule engine or global cache introduced. Service-level tests still need their owning package.

#### 3. WP-02.b — Python source preparation, structural traversal and lexical evidence

##### 3.1 Existing symbols and reuse decisions

| Reference source | Current behavior | Implementation direction |
|---|---|---|
| `python_source.py:27–61` `get_parso_grammar`, `_check_syntax` | silently loads default grammar on unsupported requested version; CPython compilation can suppress false syntax errors | explicit grammar availability; independent syntax confirmation only, no semantic fallback |
| `python_source.py:64–110` `import_paths`, `dotted_head`, `_local_names` | extracts imports, dotted heads, local names | retain useful grammar-aware helpers, broaden only proven forms |
| `python_source.py:112–267` `Bindings.canonical/value/_rhs/_invalidate/_visit` | name use maps, aliases, class/function scopes; raw fallback for unbound heads, conservative write invalidation | one lexical resolver with declaration kind, proof, ordered provenance and conservative joins |
| `python_source.py:269–340` `PythonSource`, `python_source` | lazy preparation, single mutable registry analysis slot, 64 entries/1M chars and live weakrefs | reuse one immutable prepared tree, distinct registry projection and bounded lifetime |
| `parso_analyzer.py:71–145` `_safe_string_literal`, `_safe_primitive_literal`, `_arguments`, `_argument_items`, `_extract_trailer_args` | raw string fallback; kwargs dict can lose occurrence order | strict literals and ordered argument facts; keep existing display projection only if evidence supports it |
| `parso_analyzer.py:165–312` `dict_entries`, `string_nodes`, `filter_nodes`, `doctype_node`, `call_parts`, `_extract_decorators`, `_extract_params` | partial shapes and first dotted call, current ParamInfo | extend structure once; no separate detector lexer |
| `parso_analyzer.py:360–1252` `analyze_python`, `_analyze_source`, `_record_frappe_call`, `_record_doc_method_call`, `_try_extract_call`, `_visit` | shared registry-sensitive editor/index analysis | preserve symbol/call/hook projection; add reusable structure in same preparation |
| `parso_analyzer.py:1512–1687` `document_type`, `child_doctype`, `query_table_type`, `expression_members`, `receiver_type` | current document/child/QB inference | reuse only proven receiver and schema facts; do not infer from variable name |
| `models.py:293–421,495–512` | `SyntaxErrorInfo`, `ParamInfo`, `FunctionSymbol`, `FrappeCallSite`, hook calls, `PythonFileAnalysis` | extend shared records only where consumed; request-local node identity stays out of index |

##### 3.2 Prepare source without replacing the grammar

Use pinned Parso 0.8.7 with the selected actual grammar. Validate UTF-8 representability and source size before preparing; no line-ending normalization. The WP-01 SourceMap already defines canonical half-open code-point offsets. Keep native Parso physical positions until a deliberate conversion through that map. Record native grammar identity, exact source and syntax/structural coverage separately. `get_parso_grammar` must not substitute a different version on NotImplementedError. Where the runtime-compatible CPython syntax verdict is allowed by P04-A, it confirms syntax only; no use of AST as a second semantic tree. Preserve `SyntaxError` exact representable positions, no fake one-character EOF range. If valid PEP 695/701 source is accepted by the qualified verifier but CST lacks structure, facts are partial in affected regions; do not report syntax invalid just because traversal cannot interpret it.

Prepare and retain the immutable tree under the existing preparation lock, never during rule execution or external I/O. Build one lexical/structural index for each retained exact source/grammar. Projection sensitive to path/registry/source context must use the actual captured identity (not just version label); do not expose a mutable `source.analysis` slot that can change beneath another request. Current exact tree references remain available to live captures even after unrelated background cache pressure. Cold oversized entries are request-local, not retained to satisfy cache metrics. Context/worker ownership releases on actual exit. The later CRC section covers retirement of persistent and MCP copies.

##### 3.3 Traverse in scope order and extract all call trailers

Use deterministic preorder node identities in the local immutable CST view. Store parents and ordered children; NodeRef confidence is proven/recovered/unknown. These are parse-local references, not persisted IDs. Do not duplicate every native CST node into a second AST. In `Bindings` make declaration pass and use-resolution pass part of one preparation. In `_analyze_source` extend the existing visitor or a fact-building visitor of the same prepared tree. Record each node's scope and enclosing region; do not run a new recursive walk from every rule.

- Establish module/class/function/lambda/comprehension scopes. Predeclare names including parameters, assigned names, imports, `global`, `nonlocal`, destructuring, with/except/match and assignment expressions. Function defaults, decorators and class bases belong to the enclosing evaluation scope; method body must not inherit class lexical locals. Comprehension first iterable belongs to outer scope; target, body and conditions belong to its own scope. The current `_visit` scopes are a starting point, not proof all these cases work. Nested owner boundaries prevent parent-body analyses attributing child calls to parent. Track source order and control region identity independently from runtime dominance.
- At each `atom_expr`, traverse base and trailers in order. Attribute/subscript/parenthesized receiver identity is structural. On every call trailer, capture full span, callee span, raw path if available, receiver ref, canonical path only if proven, binding/provenance, ordered arguments, owning class/function/scope and expression role. For `frappe.cache().get(key)` capture the inner cache call and outer `get`, where receiver references the first call; do not assert an arbitrary canonical `frappe.cache.get` API. `factory()()` likewise has two calls. Walk calls nested in arguments and defaults without double-emitting them. Preserve async/await context and recovery flags.
- Store `ArgumentFact` for each explicit positional/keyword/star/double-star in original order. A duplicate keyword is still two syntax occurrences, even if a syntax diagnostic will later be produced. Do not turn it into a dictionary. Maintain keyword-name span separate from value and whole argument. Preserve dict duplicate keys, unpack entries and raw literal provenance. For `def f(a, /, b=1, *, c, **kw)`, kinds are positional_only, positional_or_keyword, keyword_only, kwarg; markers `/` and `*` are not ordinary parameters. Keep name/annotation/default/whole spans, not only display text. Capture decorators as expression facts with linked call ID; guest/whitelist evidence requires proven binding and argument form.
- Capture class bases/method order, assignments/targets/operators, regions, function-owned calls/assignments, literal and format expression components. Record raw literal text through source slicing. Use bounded `ast.literal_eval` on a permitted exact literal only; decoding failure yields unknown, not quote-stripping. A dynamic f-string remains a format expression, not static value. Preserve escaped percent/braces, interpolation conversion and nested format spec nodes. Use parser trivia (or bounded tokenizer for comment trivia only), never interpret text inside strings as directives. Record literal data only within the already-approved resource limits.

```mermaid
flowchart TD
    Tree["Shared recovered Parso tree"] --> Decl["Declare scopes and lexical names"]
    Decl --> Visit["Visit nodes in structural and source order"]
    Visit --> Bind["Resolve use with reaching provenance"]
    Visit --> Calls["Walk each atom_expr trailer"]
    Visit --> Owners["Owner / region / assignments"]
    Calls --> Args["Ordered arguments and receivers"]
    Bind --> Facts["Immutable PythonFacts"]
    Args --> Facts
    Owners --> Facts
    Facts --> Proj["Existing symbol and Frappe-call projections"]
    Facts --> Diag["Later diagnostics"]
```

##### 3.4 Conservative data flow, not execution

Retain the original lexical declaration and raw name even if semantic Frappe resolution fails. Python unbound `frappe` is not proof of import. Canonical aliases from `import frappe as f` or `from frappe import get_doc as g` require actual reaching declaration; use existing re-export mapping only with approved evidence and actual module context. For local shadow before assignment, don't use outer global or future assignment. A stable module import can be referenced in function only when conflicting rebinding is excluded. Closures/dynamic module globals and unsupported assignment forms remain unknown. For mutable alias, track shared identity; mutation through any alias or unknown escape invalidates affected static value. No function calls evaluated or imported.

For each if/try/match path copy incoming abstract binding state; join equal proven identities only if every reaching branch agrees, include implicit no-op branch. Loop includes zero iterations, changing backedge makes value unknown rather than unbounded fixed-point search. Handle finally writes after join. Unknown exception/control transfer invalidates affected bindings, not unrelated independent ones. Honor the 4,096 transfer-step/128 tracked-identity per-function bounds where P09/P13/P15 require them. Rule-specific proof of persistence, dominance, transaction behavior or security remains with owning rule package.

**Illustrative input and expected structure (synthetic, not new canonical tests).**

```python
import frappe as f

def outer():
    result = f.cache().get("key")
    def inner(f):
        f.get_doc("Customer")
    return result
```

Outer has the two chain calls; inner has one call on a shadowed binding. No canonical Frappe identity in `inner`. `f.cache()` callee is resolved only through imported `f` and actual registry mapping; `get` receiver is the call result. Exact text slices of callee/args/whole recover the original. Compare separate `frappe.get_doc` calls using imported alias versus bare unbound name, and `def x(): f.get_doc(...); f = object()` where the earlier local is not the imported global. For `d = {"a": 1}; e = d; unknown(e); use(d)`, subsequent literal value is unknown, not `{a:1}`. For equal then/else assignments to the same proven constant, preserve identity; for differing values or missing branch, mark unknown. These are structural facts, not decisions to emit diagnostics.

##### 3.5 Existing projections and integration

Retain `analyze_python`, `PythonFileAnalysis`, editor call/attribute/hover functions and existing registry roles. Migrate `_record_frappe_call`, `_record_doc_method_call`, hook-wrapper extraction and document/QB inference to the shared facts, preserving exact existing reference matches and symbol ordering. Existing flags used by old consumers cannot be retired just because the new fact layer exists; retire rule-specific judgments only after approved replacement and migration prove every necessary consumer. No independent parse for translation or hooks. Use the approved typed lookups (section 6) instead of fetching mutable current metadata. No `diagnostics` imports from shared engine modules. If an editor consumer path outside this slice must change atomically, record the exact required file and obtain admission; do not silently broaden scope or leave a second parser active.

**Concrete tests.** the exact in-plan contract and acceptance sections reproduces P04-A named tests. For `test_all_call_trailers_and_ordered_args`, assert both calls, callee/receiver refs, duplicate raw args and star/double-star order, and incomplete flag. For `test_function_owner_excludes_nested_and_defaults`, assert exact owner IDs and different header/body context. For `test_signature_kinds_and_exact_ranges`, assert four correct parameter kinds and original name/default slices. For `test_alias_shadow_and_forward_local`, `test_nonlocal_global_class_and_comprehension`, `test_branch_join_unknown_and_mutable_alias_escape`, compare actual canonical path and provenance and prove unknown is not a match. For `test_comment_trivia_not_strings` assert only actual comments. For recovery verify proven sibling, unknown scope and no fabricated EOF span. Existing one-parse/registry-change tests (`test_semantic_tokens.py:229–282`) are real source assertions: eight concurrent consumers, 80 unrelated files, one parse across retained live revision, same tree on registry change with revised alias projection. Preserve those assertions; change only obsolete instrumentation. Test new facts via `test_facts_python.py`, plus admitted static-analysis and registry regression files. Do not modify out-of-scope span tests.

**Exit:** exact immutable Python structural contract and existing projection equivalence; explicit grammar and recovery outcomes; shared retained-revision parse invariant; no detector logic.

#### 4. WP-02.c — Native JavaScript bootstrap and shared structural analyzer

##### Existing scanner and reason to replace internals

`js_analyzer.py:48–258` `_tokenize_js` returns token lists, error info and delimiter pairs; drops comments, estimates regex/division and decomposes templates. `JSScan._chain` (304–309) and `_bind_import` (311–334) resolve partial lexical shapes, `_scan` (336–507) walks token scopes and selected calls. `_form_handlers` (509–534) and `_record_call` (535–723) provide valuable registry-based Frappe semantics. `scan_js`, `analyze_js`, cursor/hover/signature helpers at 724–end are shared with LSP and semantic tokens; preserve their functional names and caller-visible contract, not the underlying scanner. Old `_Tok` and bracket-environment assumptions are implementation details, not a second parser contract.

##### 4.1 Native bootstrap is conditional on exact feasibility evidence

Use the exact pair `tree-sitter==0.25.2`, `tree-sitter-javascript==0.25.0`. Establish the actual local cell now, including wheel hash, module origin/version and grammar ABI probe. Add the two exact native pins to the declared development/test dependency inputs and corresponding lock; keep the release native payload separate from the pure bundled runtime lock. Install missing declared dependencies in the local development environment. A missing local compatible cell makes JS analysis unavailable; it does not prevent independent work. Full platform matrix and immutable VSIX certification belong to WP-07. `python/lsp_common/native_bundle.py::configure_native_bundle()` is the admitted bootstrap path. Read P22-A §3 for the exact manifest/layout (quoted in the exact in-plan contract and acceptance sections). Select the installed target using actual interpreter, ABI, CPU/OS/libc and extension-host identity; validate roots under immutable install, every selected file hash, exact version/module origins and grammar ABI before using `Language(tree_sitter_javascript.language())`, `Parser(language)`. Reject mismatched or missing cells, symlink escapes, manifest duplicates and unlisted binaries. No next-minor substitution, environment parser override, JS subprocess or downloaded fallback. Existing pure package strategy stays unchanged. Implement the shared bootstrap and narrow startup calls here, before the new parser can be imported by LSP or standalone MCP. Embedded MCP reuses the LSP engine. In pure checkout unit tests, explicitly construct the shared parser factory with the verified local test pair. For actual LSP and standalone MCP subprocess tests, stage the native bundle under a temporary development checkout and launch its entrypoint with the matching verified interpreter; no installed-environment fallback. Implement the current-cell portion of the existing Plan 06 `build/package_native.py` at WP-02: stage the verified binding wheel and grammar wheel and generate the same manifest fields for the single tested development cell. Require exact versions, publisher hashes, actual origins, SOABI, platform tags, RECORD and ABI. A development manifest is explicitly non-release and accepted only by the test launch from the development staging tree; the installed bootstrap accepts only release manifests with the complete required target cells. Reuse the same verification and selected-root import code. Complete all-target staging and release-manifest generation at WP-07. Do not alter the installed extension import strategy. Exercise real LSP and stdio with the qualified staged native layout at cutover. Installed extension startup must require its exact immutable manifest and must never silently fall back to the development interpreter packages.

##### 4.2 Replace scanner internals with one parse and tree projection

Use UTF-8 bytes from exact capture, not normalized text. Parse once per retained source/grammar; never `.edit()` shared cached tree, and isolate mutable Parser per worker or synchronized owner. Cache immutable language only after probe. Map byte offset pairs to canonical code points via WP-01, with explicit missing/ERROR nodes and confidence. Parser grammar is not an ECMAScript runtime; early semantic errors unverified by grammar are not invented syntax findings. Whole unavailable capability for parse failure/unsupported grammar, PARTIAL for affected recovery and scopes. Independent complete siblings may be used where scope remains proven. No scanner fallback, even for malformed cursor.

Implement structural scope declaration and lookup before interpreting calls. Program imports, hoisted function/var declarations, function params, `let`/`const`/class block declarations, catch/loop/destructure targets and named function-expression scope must have correct owner. Temporal dead-zone/hoisted-uninitialized use shadows outer Frappe globals even before declaration. Object properties and labels are not lexical variable reads. Distinguish arrow lexical `this` and class/method `this`. Resolve supported Frappe environment globals only when captured environment establishes them and not shadowed. Module import identity, aliases, computed constant property and assignments need proof; dynamic property or write/unknown mutation invalidates affected alias. Preserve raw path even when canonical unavailable for later upstream structural parity. Do not execute JS or load module.

Walk every call, including call results and optional chains. Retain `JsCallFact` node/callee/receiver, argument order/spread flags and scope/owner/form binding; for object arguments retain member order, duplicate keys, spread, computed/shorthand/method shape. Resolve form registration using captured registry and callback parameter identity. A renamed parameter `form` is valid when it belongs to proven form callback; an inner `frm` merely named like the conventional receiver is not. `frm.doc`, child row `cdt/cdn`, field reference roles and method identity follow existing metadata, not arbitrary object properties. Preserve actual decoded string text and raw quote/escape spans; template interpolation is a sequence of text/expression segments (including empty/nested), tag flag, not scalar text. Regex literal versus division from syntax tree; comments only true trivia. Decode supported JS escapes statically without executing. Ambiguous invalid escape unknown.

```mermaid
flowchart TD
    Bytes["Exact UTF-8 captured bytes"] --> Native["Qualified Tree-sitter parser"]
    Native --> Decl["Declaration and scope index"]
    Native --> Nodes["Call, object, member and template nodes"]
    Decl --> Resolve["Resolve lexical identity at use"]
    Nodes --> Resolve
    Resolve --> Ref["Registry / form projections"]
    Resolve --> Fact["JavaScriptFacts with mapped NodeRefs"]
    Ref --> Editor["Cursor, hover, signature, semantic tokens"]
    Fact --> Embedded["Embedded JS / translations / diagnostics"]
```

##### 4.3 Migrate editor projections, not public features

Keep `JSScan`, `scan_js`, `analyze_js`, `use_js_scan`, `JSFileAnalysis`, `JSReference` and existing registry behavior. Port `_form_handlers`/`_record_call` business logic from token indexes to structural arguments and member roles. `extract_js_cursor_context`, `extract_js_hover_target`, `extract_js_call_at_position` select smallest containing structural node/argument, preserve existing cursor prefixes/signatures and field/form metadata. A bounded local text prefix is allowed only for incomplete display, not diagnostic semantics or alternate lexical parser. `use_js_scan` exact match includes text, path, grammar and registry identity. Registry change rebuilds projection without reparsing retained syntax. No parallel old tokenizer or compatibility alias after coherent cutover. Use the existing eight-entry cache ceiling, no oversize cold entries or independent MCP cache. If actual `lsp_server.py`/`semantic_tokens.py` call-site changes are needed beyond inherited WP-02 scope, stop at a buildable boundary and obtain coordinated admission for atomic migration. The WP-02 semantic token allocation is narrow; an allowlist row is not general permission to redesign it.

**Worked examples.** `debounce(fn, 1)()` has two call facts with linked receiver, even though not Frappe API. In a proven client context `frappe.ui.form.on("Sales Invoice", {refresh(form) { form.set_value("status", "Draft"); }})`, callback parameter is a form binding, and the `status` field role depends on the registry and known DocType. In `function nested(frappe) { frappe.call("x.y"); }`, raw path exists but shadowed parameter is not Frappe. In `{method: "a.x", ...opts, method: "b.x"}` retain three ordered entries; do not pick a target if unresolved spread/duplicate shape makes dispatch uncertain. `let s = \`Hello ${name}\`;` is not a literal constant; retain the expression. `/\/\//` is regex, `a/b` division, `// actual` real comment; only latter is comment evidence. Emoji preceding a call adds four UTF-8 bytes but one code point; test against original slices, not parser-byte columns.

**Concrete tests.** the exact in-plan contract and acceptance sections contains every P04-B named test. Assert chain receiver relationships and optional/computed flags, predeclaration shadowing and object versus block scope, actual module alias/reassignment behavior, callback parameter identities, segment/raw ranges and tags, ordered spread/duplicate members, recovered sibling versus uncertain scope, Unicode round-trip and one parse across editor/facts. In `test_js_shared_scan_and_scoped_values` (reference `test_semantic_tokens.py:283–309`) old `_tokenize_js` instrumentation expects a single scan plus two canonical calls. Port the counter to actual native parse and preserve assertion values. `test_js_arrow_shadowing_and_filter_values` (310 onward) tests aliases, arrow parameter shadowing, renamed form parameters and foreign imports; retain. Verify `test_versioned_registry.py` existing JS cursor, alias lifecycle, completion, signature/hover cases. Runtime cell and installed VSIX qualification cannot be inferred from these tests. Use `test_facts_javascript.py` in local development environment; no host installation. Native unavailable means no complete JS/embedded coverage, not green.

**Exit:** single qualified structural parser drives shared JS semantics; exact byte mapping/recovery, proven client bindings, existing projections and no scanner fallback; later installed host/package proof remains required.

#### 5. WP-02.d — Strict positional JSON and embedded-source mapping

##### Existing behavior and ownership

`bench_graph.py:630–705` `_parse_doctype_json` constructs shared DocType metadata; `_parse_file_payload` at 1154–1214 uses `json.loads` for fixture/custom records and stores decoded payload; live overlay paths do equivalent work. `SchemaMerger._ensure_customization_cache` and `get_effective_doctype` apply indexed metadata. `validator._validate_json` (209–228) currently parses via `json.loads` and approximate syntax positions. WP-02 adds positional diagnostic facts in `diagnostics/facts/json.py`, not a replacement schema service or second workspace index. The old validator is not an admitted modification here; its later cutover uses this provider.

##### 5.1 Build strict parser from captured text

Implement `parse_json_facts(text, source_map, *, cancellation) -> FactResult[JsonFacts]` with the exact `JsonNode`, `JsonMember`, `JsonStringMapping`, `JsonFacts` records in the exact in-plan contract and acceptance sections. Use bounded recursive descent or iterative stack. Token grammar is strict JSON, not JSON5/JSONC. At object entry require quoted key, colon, value, then comma or closing brace; maintain occurrence count per decoded key. Arrays store ordered element IDs, including null. Preserve all object members even equal keys; path query includes typed key/index and duplicate occurrence. Recognize numbers strictly (no leading zero or nonfinite tokens); preserve raw spelling, bounded decoded value or unknown if representation would overflow. Only JSON whitespace accepted. Strictly decode escapes, control chars and surrogate pairs; use standard scalar decoder only after validating a token, not a second full-document parse. Record absolute raw spans and independent completed nodes; on first trustworthy error stop, return PARTIAL with actual issue, not a guessed repaired document or last-good schema proof. Empty source, invalid escapes, unexpected EOF and over-budget state need explicit issues/uncertainty. Zero-width syntax anchor allowed only by exact approved CR22 parser/error pair; never widen a bad position. Use cancellation during traversal and decoding, source size admission and approved resource clauses. No unapproved numeric depth cap invented; if exact depth/node budget required but not defined, stop and seek scoped clarification rather than choose silently.

**Worked example** `{"x":1,"x":2,"field":null}`: one object, three members, x occurrences 0 and 1 (use the approved occurrence numbering convention at implementation), different key/value spans, null node present rather than absent. Reject `{"x":1,}`, `// comment`, `{a:1}`, `NaN`, malformed `\u` and unterminated strings. A full schema may still exist in the index for an older disk revision, but it cannot certify a malformed live record's structure. A completed independent member with valid ancestry can retain positive evidence; do not assert absence of keys from incomplete root.

##### 5.2 Recognize only approved embedded contexts

Determine document role using verified indexed path kind and actual record shape/discriminator; for pathless snippet only explicit unambiguous supported record shape. P04-C allowlist: DocType fields or verified Custom Field `depends_on`, `mandatory_depends_on`, `read_only_depends_on` with exact `eval:` prefix; Property Setter `value` for those properties with verified target; Client Script `script` for verified record. `fetch_from` is a structured link/field reference, **not JS**. Random `script` or `eval:` text, label/options, Server Script, Jinja and print formats are plain/unsupported contexts here. No new JSON expression autocomplete. Extract `EmbeddedJsUnit` with source identity, node id, kind, owner DocType if known, prefix and mapping. Use same shared parser on distinct decoded units; expression can have synthetic parentheses if necessary, require one expression root, reject additional statements. Never produce evidence from synthetic wrapper text. Unknown owner may still allow independent structural facts but not schema-dependent certainty.

##### 5.3 Reversible coordinates and raw source preservation

For each eligible literal construct decoded boundary array, one absolute raw-host position per decoded code-point boundary, length `len(decoded)+1`. Beginning is immediately after opening quote. Raw `\n`/`\"`/`\\`/`\uXXXX` each contribute one decoded scalar, advance raw length; valid escaped surrogate pair contributes one scalar spanning both sequences. Plain scalar advances one raw code point. No boundary inside escape or surrogate pair. For inner parser native byte offsets first convert to inner Unicode offsets, subtract synthetic prefix count, add removed `eval:` prefix count, then index the array for both endpoints. Verify endpoints within actual expression and representable raw boundary; reject synthetic or split escape mapping. Preserve decoded and raw separate. Later quick fixes re-encode only replacement text under P17/P18; this package never edits or normalizes literal.

```mermaid
sequenceDiagram
    participant J as JSON source
    participant M as Literal mapping
    participant S as Shared JS parser
    participant F as Host fact adapter
    J->>M: Strict decode one eligible literal
    M->>M: Record raw boundary for each decoded offset
    M->>S: Actual decoded expression with tracked wrapper
    S-->>F: UTF-8 node span
    F->>F: Convert byte to inner code-point boundaries
    F->>M: Remove wrapper and restore eval prefix
    M-->>F: Verified raw-host span or mapping issue
```

Example raw token `"eval:doc.x == \"😀\""`: `doc.x` begins at raw index 6 relative to opening quote; exact five-character host slice is `doc.x`. The escaped quote maps as a whole two-character sequence and emoji as one code point (two UTF-16 units later). Example raw JSON `"\uD83D\uDE00"` represents one scalar; boundary array contains only content start and end, not the middle of the pair. Unpaired surrogate makes mapping/embedded source unavailable; JSON syntactic acceptance and scalar usability are separate. If native JS unavailable, do not replace with another parser or claim expression clean. JSON COMMENTS returns empty host tuple; embedded JS comments retain separate source domain and P06 suppression rules.

**Concrete tests.** the exact in-plan contract and acceptance sections exact names. Assert duplicate key/member order and spans; valid `null` distinct from missing; strict reject comments/trailing comma/nonfinite; exact error boundary at EOF; explicit partial/cancel at bounds; only approved fields become JS, `fetch_from` is reference; verified/unverified Client Script owners; round-trip escaped quotes, surrogate pair, astral, CRLF and synthetic offsets; same shared parser used per distinct unit, no arbitrary JSON string parsing. `test_facts_json.py` is admitted; existing schema/custom precedence and live overlay tests remain regression gates without new scope to edit them. CRC projections use these same records when exact source provenance needed (section 9), not a new parser.

**Exit:** strict positional fact provider with exact members, roles and reversible mapping; no schema duplication, arbitrary eval or rule diagnostics.

#### 6. WP-02.e — Captured schema/symbol/registry lookup, hook provenance and invocation binding

This slice combines three related responsibilities: static resolution of effective metadata, extraction of actual hook declarations, and version-qualified invocation contracts. They share existing services and typed dependency observations. Do not introduce separate metadata caches for diagnostic providers. If large, admit and implement e1 (schema), e2 (symbol/registry/binder), e3 (hooks) independently; A03 only blocks the affected chain semantics, not e1/e2 or independent hook facts.

##### 6.1 Effective schema and role-sensitive reference facts (e1)

**Existing code.** `site_context.py:19–70` resolves `SiteContext(site, apps, source)` via private `_site_config_apps` (only returns validated installed app identifiers), a site `apps.txt`, or bench fallback. `schema_index.py:14–53` `customization_targets` and `changed_doctypes` drive incremental invalidation; `_relationships`, `_children`, `EditorSchemas.build/get/incoming_links` (63–169) construct shared metadata and reverse edges. `schema_merger.py:142–190` caches customization records, `get_effective_doctype` (216–394) combines base, custom fields/property setters, controller data and hooks; `document_bindings` (399–431) associates source with document/event owners. `bench_graph.py` already exposes DocType and field query APIs; root `models.py` provides `DocTypeSchema`, `DocTypeField`, `EffectiveDocType`, `BenchSnapshot`. Preserve all existing metadata display and lookup semantics where not superseded by explicit diagnostic certainty contracts. `semantic_tokens.py` has an admitted narrow neutral controller lookup migration, not a token-format rewrite.

**Build a typed lookup adapter.** Use exact P07-A `DocTypeLookup`, `FieldLookup`, `FieldRole`, `DocTypeReference`, `FieldReference` and port signatures in the exact in-plan contract and acceptance sections. At capture time use authorized, pinned scope, registry, membership/order provenance and completeness; a bench list with active site name is not verified site membership. Do not expose the private site's raw configuration or broaden source reads. Return PRESENT / ABSENT / NOT_INSTALLED / UNKNOWN as specified. Absence requires all relevant authorized contributors complete and unambiguous. `NOT_INSTALLED` requires a known indexed owner and verified exclusion, with no alternative effective definition. For a missing owner with unknown membership, return UNKNOWN. Exact case-sensitive field key and unique normalized DocType lookup follow existing behavior; collisions are unknown, not dict-last-wins. `None` kind or flag is unknown, not false; legitimate complete record defaults can still be false. Use existing `EditorSchemas`/`SchemaMerger`, with base + ordered Custom Fields + allowed Property Setters, retaining source provenance, type/coercion and record order. Do not guess unsynced DB customizations or query DB to fix absence.

Extend neutral snapshot contribution/readiness/fingerprint inputs in admitted `models.py`, `schema_index.py`, `schema_merger.py`, `site_context.py` only as necessary. Keep metadata readiness independent from Python symbol readiness, per app/kind and affected customization target. Invalidate old/new customization targets on change/rename; invalid unknown-target custom data makes affected scope uncertain. Include `is_submittable`, effective `fetch_from`, expression props, kind/options, provenance and completeness in relevant fingerprint; propagate table child change to parent relationships, observe each independently looked-up link. No new all-workspace scan per lookup. Preserve shared schema record reuse; compact projection in section 9 cannot discard consumed fields. Use one request-local memo keyed by captured scope, exact queried identity and role; replay actual observed dependencies on cache hit.

**Extract reference occurrences from prepared calls.** Walk shared call/attribute facts, using actual registry `ArgSpec`/`JSArgSpec` roles to identify operands. Do not validate every string argument. Exact `DOCTYPE` / `SINGLE_DOCTYPE`, primary/secondary (`primary_doctype=False`), `FIELD`, `FIELDS`, `FIELD_VALUE_MAP`, `FILTERS`, table/child and related roles only. Document dictionary form `frappe.get_doc({"doctype":"Customer","customer_name":"Alice"})` produces DocType value and field key, not name/value as field. A filter triple `[field, operator, value]` identifies only field; quadruple `[doctype, field, op, value]` uses independent target schema. Preserve duplicate occurrence, unpack/dynamic unknown, proven independent references; no fake field from arbitrary SQL expression or unbound object. Use actual document binding for direct member access, not name `doc` or `frm`; use captured child metadata, do not substitute parent when child unknown. Table-operation rule uses only explicit approved table operand and supported API, not generic `get`. If registry major unverified use only independently established invariant roles, never latest-version substitution. Keep branch-specific predicates, evidence assembly and suggestion action logic in later packages. Suggestion port only uses captured authorized candidates: at most 64 DocType candidates and 256 effective field candidates scored by approved SequenceMatcher ordering/threshold (0.60) and at most five returned; no automatic choice or leaked uninstalled names.

**Example and oracle:** synthetic `Sales Invoice` with `items` Table options `Sales Invoice Item`, `customer` Link, child `qty`. `doc.append("items", {"qty": 2})` yields parent table ref and independent child field ref, including child schema dependency. `doc.append("customer", {"qty": 2})` identifies explicit non-table operand; cannot assert a child owner. If options unknown, record parent present + unknown child. `frappe.get_list("Sales Invoice", filters=[["status","in",["customer","grand_total"]]])` yields status as field reference, not strings in value array. `frappe.get_doc("Uninstalled", name)` in verified site yields separate not-installed outcome, not missing bench schema. Add a formerly absent field under same name and verify the previously observed negative dependency changes, without reparsing unrelated source. In known empty scope, absent differs from incomplete metadata. P07-T47–50 cover prepared reference sharing, exact negative dependency and capture roles; the exact in-plan contract and acceptance sections for exact routed assertions. Other P07 rule predicates/transport tests are owning packages' responsibility. Preserve original effective customization, semantic token and field-reference regressions.

##### 6.2 Static symbols, registry and symbolic binder (e2)

**Existing code.** `DepInspector._locate_module_file`, `_read_module_text`, `_analyze_module`, `_deserialize_analysis`, `_resolve_relative_import`, `resolve_indexed`, `resolve_symbol` (`dep_inspector.py:56–end`) already resolve static module paths/re-exports and indexed function/class metadata. Some paths strip target text and external safe-read allows empty roots; that behavior cannot establish diagnostic authorization or absence. Reuse useful traversal and data projections, not insecure proof assumptions. `signature_help.py:11–89` has `ParsedParam`, `ParsedSignature`, `parse_method_signature` that tracks delimiters/quotes, `/`, `*`, varargs and LSP UTF-16 label offsets, plus active-parameter display selection. A display string is not proof of runtime default or forwarding contract. Registry owners `types.py`, `resolver.py`, `hooks.py`, `js_apis.py`, `py_core.py`, `py_db.py`, `py_doc.py`, `py_client_perms.py`, `py_runtime_utils.py`, constants and version deltas already provide signatures/roles/aliases. Extend those existing metadata objects and only admitted exports/versions; never build a new rule or API registry.

**Symbol lookup steps.** Validate actual exact dotted path grammar at the appropriate role, no stripping significant whitespace or fuzzy resolution for invalid target. Use pinned authorized captured module and export lookup, including exact prefix attempts, relative import context, imports, re-exports, symbol provenance and completeness. No arbitrary module import/exec, path construction from user text alone, broad filesystem fallback or dynamic introspection. Keep existing five-hop re-export bound, cycle/depth/dynamic `__getattr__`/ambiguous export/binary/denied root/unreadable scope -> unknown, not absent. A present module is present kind module, not missing function. Preserve public indexed navigation result while diagnostic proof can be unknown if binary export not certified. Return typed `HookSymbolLookup` (also reused for `python_callable`, endpoint/patch lookup), real parameter kinds/defaults, optional exact authorized LocatedSpan, callable mode and whitelist only if proven. Bound method receiver removal only when actual static/class binding is proven; unbound instance still needs `self`, no name-based drop. Missing signature None differs from proven empty tuple. Observe all attempted modules/symbols and negative dependencies, including source identity for on-demand raw RHS. Exact metadata lookups follow P19 key shapes and state/reason; not all-catalogue invalidation by default.

**Invocation metadata.** Add only the approved neutral `InvocationContract` / `ApiLookup` and JS invocation metadata shapes (the exact in-plan contract and acceptance sections). Preserve existing editor signatures, argument roles, tombstoned API information and alias lifecycle. For JavaScript use immutable `JSMethodSpec.invocations` tuple and `JSMethodPatch.invocations` with UNSET semantics; `_apply_js_method_patch` explicit replacement and `_alias` retain tuple only where approved alias propagation permits. Check unique nonoverlap by form/version and target/payload roles, validate since/until from evidence, not guessed dates. Forwarding proof is a separate axis from API role and availability. Missing contract None means unknown, not permissive direct invocation. Unknown version is not known latest. Version-independent role facts only if independently established. Preserve exact VCP rows 01–03,12,19–20,46–47 in the exact in-plan contract and acceptance sections; no semantic changes to default policy or diagnostics in this slice.

**Binder implementation walkthrough.** Add shared neutral symbolic binding behavior to `signature_help.py`, separate from display parsing. The approved contract's exact inputs/return semantics and callable mode are in P08-A/P09-A/P10-A; reuse existing prepared parameter and argument facts, do not define competing public interfaces. Build ordered positional arguments and keyword occurrences; expand static tuple/list `*` and proven string-key dict `**` only when complete and no duplicates, otherwise affected slots unknown. Map positional arguments to positional-only or positional-or-keyword parameters in order. Additional positionals accepted only by vararg. Process actual forwarded keyword names; reject/mark duplicate or invalid direct call shape according to contract; positional-only cannot be supplied by named keyword, but a separate `**kwargs` can accept names not binding positional-only slots. Keyword-only requires appropriate key. Default presence and variadics mean not missing; unbound receiver counted unless proven bound. Missing required after known forwarding is different from uncertain/malformed invocation. A concrete failed binding vs unknown determines later predicates, not a diagnostic from binder. Preserve span of argument and parameter origin. No actual call, no imported signature introspection. Registry display parsing alone not enough to manufacture defaults or positional kinds.

**Version-qualified adapter before binder.** Verified v15 `get_newargs` retains keyword names present in signature or all if `**kwargs`, always strips `flags` and `ignore_permissions`; direct invocation has no such filter. Permission query conditions: one positional user plus keyword doctype filtered through actual forwarding. has_permission: bind `doc, ptype, user, debug` as exact keyword forwarding via `get_newargs`, not synthetic positional or `permission_type` variant. doc_events: direct `(doc, method)` plus only actual proven event-specific shapes, wildcard not presumed complete. Website context/cache v15 direct positional context/path, possible None; social-login actual consumer unproved, affected branch remains incomplete. P09 `frappe.call` version-qualified forwarding before binder; do not blindly expand mapping named args or insert stripped controls. Enqueue forwards only proved job kwargs after framework controls; no whitelist by default. JS/HTTP/queue/controller adapters need own pinned proof of actual forwarding. `frappe.get_attr` lookup role not required-argument invocation. Job-name deprecation is conditional per exact VCP-19; no indiscriminate keyword replacement. Do not alter existing registry hints unrelated to approved metadata or invent aliases.

```mermaid
flowchart TD
    Call["Prepared ordered call facts"] --> Shape["Match exact registry shape and version"]
    Shape --> Target["Resolve target and binding mode"]
    Target --> Proof{"Forwarding proven?"}
    Proof -->|No| Unknown["Unknown invocation coverage"]
    Proof -->|Yes| Adapter["Apply exact adapter forwarding"]
    Adapter --> Binder["Bind ordered inputs to parameter kinds"]
    Binder --> Result["Known bind result / missing / invalid / unknown"]
    Result --> Rule["Later rule selects approved predicate"]
```

**Worked examples:** for `def f(a, /, *, b, c=1, **kw)`, direct call `f(1,b=2)` binds all required; `f(a=1,b=2)` does not bind positional-only `a` just because kw accepts name; `f(1, **unknown)` cannot prove `b` missing; `f(1,b=2,**{"b":3})` invalid duplicate, not simple missing. For verified v15 permission query target `def permissions(person, *, doctype=None)`, positional user maps to person, no literal parameter-name requirement; doctype forwarding known, compatible. For verified v15 call `def fn(*, flags):...`, supplied flags are stripped by `get_newargs`, so actual binder sees missing flags; later action rules cannot auto-insert a stripped value. Unknown version or adapter produces unknown, not a guessed successful bind. Keep tests synthetic and independently derive expected binds; use `test_registry_python_tree_and_hooks.py`, `test_versioned_registry.py`, `test_static_analysis.py` and fact tests in this slice. Exact VCP cases and runtime certificates remain later acceptance gates.

##### 6.3 Static hook values, assignment provenance and ordered lookup (e3)

`hooks_evaluator.py` has `_HooksEvaluator` (`_tick`, `_record_opaque`, `evaluate_module`, `_eval_stmt`, `_eval_expr_stmt`, `_eval_mutating_call`, `_eval_expr`, `_eval_fstring`, `_eval_add_chain`, `_eval_atom`) at lines 39–425. `evaluate_hooks_text` at 428–451 uses shared PythonSource tree; `merge_indexed_hooks` at 906–1038 builds effective contributions from snapshots; `_find_hook_line` at 868–893 searches text for display location. Retain its bounded static evaluation, not a second interpreter. `hook_index.py` already builds traced hook usage metadata; inspect actual consumer before extending only required dependency/index facts. Hook lookup is only in verified role/context, not any Python file with variable name `hooks`.

Extend evaluator-owned values to carry immutable origin facts for nested keys/values and assignment/update use sites. Track statement/lhs/rhs spans and nested occurrence index. Use actual CST nodes and SourceMap; external registration locators point to own authorized source identity, never current caller span. Preserve supported literals, bounded static variables, concatenation, supported fstrings, version aliases, `+=`, subscript assignment, and emulated `.update`, `.append`, `.extend`, `.setdefault` only. Do not execute project operations. Dict update replaces overwritten key origin, list append/extend retains separate indices; setdefault on existing key retains its origin. Reassignment invalidates old effective entries; still keep structural assignments (HK-015 later uses nested assignments distinct from effective runtime registration). Distinguish use occurrence from literal origin in alias/interpolation, origin optional not automatically editable. Mutable aliases share tracked state or unknown if escaping. Unsupported conditional/dynamic mutation/malformed shape/unknown later write invalidates affected prefix; later unconditional exact replacement restores that prefix. Opaque values never silently absent. Bound `MAX_EVAL_DEPTH=16`, `MAX_EVAL_STEPS=5000` includes provenance work; cancellation in traversal. Unknown dynamic code that may mutate exports is opaque; no import or function evaluation. Shape driven by actual captured registry `HookShape`; flatten only recognized registrations, preserve all occurrences, raw name, role, source and target. `DOC_EVENTS` doctype/event/targets, class maps, callable maps, assets, override keys and targets, scheduler frequency and cron inner keys, fixtures references; unknown/non-target metadata string is not callable path. Distinguish class extension/mixins from replacement. Asset lookup app-package-relative (not repo root); reject traversal, absolute path including drive/UNC, URL, empty, symlink escape; no filesystem probe beyond captured authorized asset scope. Unknown root -> unknown.

**A03 exact gate.** Existing `SiteContext`/merged hooks may know membership without verified order. Preserve independently known membership facts even if ordering unknown; conflict presence under proven contributors is separate from winning registration. Do not infer winner from alphabetic order, discovery order or bench fallback. Implement exact P08-A lookup and P08-B/CR11 HK-008 behavior with A03 resolution only when owner-approved required contract available. Otherwise report the affected chain gate pending; independent hook provenance/target/asset/signature facts continue. List-valued overrides retain each entry; winner only if verified version handling and order. Never treat mixin accumulation as replacement conflict. Preserve historical editor display order/location where needed for parity but don't claim it is runtime proof. Unknown social-login dispatch remains blocked separately.

```mermaid
flowchart TD
    CST["Existing prepared hooks.py CST"] --> Eval["One bounded static evaluator"]
    Eval --> Value["Tracked values and nested origin"]
    Eval --> Opaque["Affected opaque scopes"]
    Value --> Reg["Shape-driven registration occurrences"]
    Reg --> Member["Verified membership"]
    Reg --> Order["Verified app and registration order"]
    Member --> Chain["Captured chain lookup"]
    Order --> Chain
    Opaque --> Chain
    Chain --> Proof{"Order proven?"}
    Proof -->|No| Partial["Membership retained, winner unknown"]
    Proof -->|Yes| Winner["Ordered chain and known winner if supported"]
```

**Worked example** (synthetic hooks):

```python
target = "my_app.events.validate"
doc_events = {"Sales Invoice": {"validate": [target]}}
doc_events["Sales Invoice"]["validate"].append("my_app.events.second")
scheduler_events = {"cron": {"0 1 * * *": ["my_app.jobs.run"]}}
```

Two distinct validate occurrences; first use span `target` and original literal origin separate, second literal origin at append. Scheduler frequency `cron`, cron key expression `0 1 * * *` is not another frequency. An unsupported `doc_events.update(runtime())` makes affected values opaque; no earlier target falsely proven current. An exact later assignment can restore known values. Duplicate identical target text in separate events has separate occurrence and exact ranges; `_find_hook_line` display fallback not diagnostic source proof. Cross-app conflict with both members verified and order unknown preserves two registrations but no winner. Record actual dependency keys on hook, hook-name, module/symbol, asset, site and completeness including misses. `facts/hooks.py` projects existing evaluator output; do not re-evaluate same captured revision if exact payload available. Pathless hook snippet may evaluate its own captured text with verified context but never update indexed app.

**Concrete tests:** exact P04-C hook names and P08-T53–58 in the exact in-plan contract and acceptance sections. Assert static assignments/nested key provenance, opaque not absent, external identity, one CST/evaluation across consumers, positive and negative symbol dependencies; add mutation examples using evaluator-owned supported forms. Preserve original hook validation, tracing, re-export and live controller/semantic token tests. Record parity of old public location and exact new provenance separately. Do not modify rule files, actual host runtime or DB, resolve A03 by inventing an order, or create a second static evaluator.

**Exit for e:** typed captured lookup and actual observation parity, exact static hook provenance, symbolic binder with version-qualified contracts, explicitly unresolved dependent cases; no rule matching or effects.

#### 7. WP-02.f — One ordered structured patch parser and lookup

##### Why the change is needed

`FrappeEngine.parse_patches_txt` in `bench_graph.py:2974–2990` currently calls `depend_on("patches", app_name)`, reads snapshot payload `text`, splits each line at first `#`, skips section headers and returns a set. This discards duplicates, suffix-based execution identity, phases and source offsets, conflates empty with missing/unknown and breaks inline Python strings containing `#`. `validator.py:_check_unregistered_patch` recognizes dotted and `execute:{dotted}` forms. Old LSP code action finds a section substring and appends at EOF; this can misplace registration. The approved replacement belongs in neutral `frappe_engine/patches.py`, not in each diagnostic or host action. P04-C defines records; **P11-A adds controlling execution-key, suffix, phase and grammar fields**. the exact in-plan contract and acceptance sections exact definitions. Do not follow the earlier P04 simplified comment stripping where superseded.

##### Implement parser and captured lookup

Walk physical lines preserving CRLF, lone CR/LF, exact code-point offsets and EOF. Use single line scan plus classification over recorded entries, O(text + entries); no per-entry source read or second ConfigParser parser. Return immutable `PatchDocument` with ordered section occurrences, entries, comments and issues, `format=empty/plain/sectioned/mixed/invalid`. `PatchSection` name/whole/body spans, close at next header or EOF; `PatchEntry` retains raw identifier, execution_key, module_identity, payload/suffix spans, comment spans, line/section index, phase state, deferred_prefix, structurally_valid and exact P04 payload states. Preserve duplicates and case/Unicode. Neutral offsets are integer pairs, no diagnostics import. `parse_patches_text(text)` pure, no file/engine calls, no rewrite. For `execute:` syntax-only verification, use shared prepared Parso grammar per approved P11-A; pure parsing cannot depend on runtime code execution. Where grammar/version proof not available, retain opaque/partial, not invented syntax error. Never use patch grammar to invoke module or run migration.

Algorithm:

1. Detect blank and standalone `#` comments; preserve gaps. Semicolon-only comment lines in sectioned INI format are comments, not P06 directives; plain semicolon unsupported until proof. Trim horizontal outer whitespace only. Parse supported `[pre_model_sync]`, `[post_model_sync]`, repeated, unknown and malformed headers distinctly; clear active phase on invalid header, preserve occurrence. Extra header suffix not safe anchor. Header-free valid entries => plain implicit pre; empty/comment-only => empty. Entries before first real header => mixed `entry-before-section`, not silently valid plain. Verified v14–16 sectioned runtime requires both sections; missing name issue at EOF only with version proof, not redundant if invalid header makes identity uncertain. Header text order not runtime phase order.
2. For module token, each dotted segment `isidentifier()` and not keyword, at least two segments; no path separators, traversal, empty segments or arbitrary trailing args. Preserve whitespace-delimited `#...` suffix **inside execution_key**, module_identity first token, suffix span separate. Do not normalize case or trim suffix. `module#note` invalid in verified sectioned runtime, not silently `module`; unverified trailing forms partial. Standalone comments separate. Distinguish structurally valid from unknown/unsupported form.
3. `execute:` inline Python preserves payload verbatim including `#` inside quoted string. Empty/whitespace-only gives exact issue. Reuse chosen grammar for isolated payload syntax with translated offsets; no general nested Python diagnostics. Arbitrary dynamic/quoted expression opaque for module resolution. Exactly dotted payload preserves module_path hint per P11-A legacy source recognition policy, not proof `.execute()` invoked. Additional `execute:` substring, continuation or `finally:` deferred prefix with unqualified semantics -> partial, no guessed phase/target. Preserve malformed entries, independent valid siblings and issues. P11-A exact reason vocabulary/phase logic remains controlling; PT-004 predicate/diagnostic belongs WP-R06, not mandatory system syntax.
4. `FrappeEngine.parse_patches_txt(app_name)` target contract `PatchLookup(state, app, path, document, source_identity, reason)` on captured indexed or live contribution. Verify ownership and coverage; missing app/unreadable/unknown -> unknown, verified absent file -> missing, existing empty -> found empty. Record typed app/patches/source observations for both positive and negative cases. Parse actual captured `patches.txt` when validating that file/snippet, not older app lookup text. Reuse one prepared document per exact source/grammar. For cross-file `patch_module`, use static authorized module lookup and exact top-level effective execute export, binder for zero-argument call (defaults/variadics, not required args), unknown for unverified async/callable/re-export. No site-membership guess for cross-app static target. Do not implement registration rule or scaffold writes.

```mermaid
flowchart TD
    Text["Exact captured patch text"] --> Scan["Physical line walk and offsets"]
    Scan --> Header["Header occurrences / body spans"]
    Scan --> Entries["Ordered raw entries / suffix / payload"]
    Header --> Format["Classify file format and phase"]
    Entries --> Format
    Format --> Doc["Immutable PatchDocument"]
    Doc --> Lookup["Captured PatchLookup with source identity"]
    Lookup --> Facts["Later patch rule facts"]
    Lookup --> Scope["Later scaffold reads current authorized raw text"]
```

**Worked input:**

```text
[pre_model_sync]
my_app.patches.init # first run
my_app.patches.init # rerun
execute:frappe.db.set_value("X", "Y", "note", "# kept")
[post_model_sync]
my_app.patches.init # first run
```

Four entries: two distinct execution keys in pre phase despite same module identity, one inline opaque execute payload preserving `# kept`, one repeated execution key in post phase. Section body spans distinct; header and EOF offsets exact. This is not a claim about which patches run in a particular site, that needs pinned runtime proof. The later PT duplicate/registration predicates consume this grammar, not a set. For empty file, document exists with zero entries; absent file distinct. For `[unknown]` subsequent phase unknown. For malformed `[pre_model_sync` do not attach next entry to former valid phase. Test CRLF raw spans and suffix extraction. An inline payload with string `"#"` must not be stripped or executed; a sentinel module never imported.

**Cutover boundary.** WP-02 can prepare the neutral grammar, contribution producer, adapters and admitted test consumer. P11-A/P24 require retirement of old set contract and raw text only at coherent migration; the old validator/LSP call sites and durable schema are not generally admitted here. If current checkout still needs old caller semantics for a buildable transition, coordinate exact cutover with their owner under authorization, not a public set alias or mixed persisted schema. Use actual `PatchDocument` for adapted consumers, derive membership query where needed without reducing document to set. `facts/patches.py` is reserved but P04 §4 says unnecessary for pure pass-through; create only if actual approved diagnostic adaptation requires logic, otherwise direct context output. Do not create a wrapper merely because allowlist contains it. Patch scaffold must later capture exact original text, not reconstruct from compact entries. CR-C-T07 parity includes suffixes, phases, duplicate, comments, live overlay and scaffold; action and TypeScript tests later owners. WP-02 test files `test_facts_patches.py`, `test_bench_engine.py`, actual original registration assertions in other tests retained. the exact in-plan contract and acceptance sections P04-C and P11-T38/39 exact references; 100k indexed patch workload belongs later performance proof, not repeated unit tests. No patch runtime execution.

**Exit:** neutral parser exact grammar and source positions, proven captured lookup states and admitted regression tests, no early cutover or legacy fallback.

#### 8. WP-02.g — Cross-language translation, formatting and message evidence

The later translation/UX detectors need literal meaning, binding and formatting operands, not a separate regex parser or arbitrary interpretation of strings. Use `facts/translations.py` to consume existing PythonFacts/JavaScriptFacts/EmbeddedJsUnit; exact records in the exact in-plan contract and acceptance sections. Existing `parso_analyzer._safe_string_literal`, static bindings and `_record_frappe_call` retain source and registry roles; JS analyzer shared decoded templates/object arguments and references; JSON uses actual raw-host mapping. Build one projection per capture/domain, preserve raw function name and lexical binding for exact upstream selector parity; raw `_` or `__` spelling alone does not certify canonical translation role where binding proof required. Use captured message API role metadata rather than assume every argument is a label/message. Preserve negative/unknown role and source owner; no rule predicate or rewrite here.

##### Implementation algorithm

1. Iterate prepared call/assignment/format expression facts. For each candidate translation function record `TranslationCall` (node/binding/raw name/first and remaining args/literal/decoded template/formatting/domain/mapping). Follow proven reaching literal/format assignment only, not later assignments or shadowed variables. `_("x")`, JS `__("x")` and structurally approved raw-name patterns distinct semantic evidence. Do not reparse Python/JS. If expression has no proven literal, decoded template None, preserve actual structure and unknown provenance.
2. Walk format parts structurally: Python percent, `.format`, f-string and concat; JS template literal (tagged distinction), concat, verified formatting API shape. Build ordered Segment and `PlaceholderToken` with decoded offsets, raw span only if exactly mapped, kind positional/named/automatic/escaped/unknown. Escaped braces and percent not missing placeholders; nested spec/conversion stays metadata, no formatting execution. Bounded token grammar from P16-A/B and approved VCP; unsupported conversion or ambiguous literal origin unknown, not arbitrary replacement. Keep raw text/code point mapping, distinguish scalar value from dynamic segment. Placeholder validation/detector selection later, not here.
3. Extract `MessageArgument` with actual callee and role, separate template from formatting operands, labels and title roles. For metadata `get_label` require proven method/owner and label provenance before later rule can interpret; already translated/default/context-aware label excluded as applicable. VCP-47 does not establish universal `get_translated_label` equivalence; unknown provenance partial. `raw_name` maintained for approved upstream structural matches, no new branches. `_("Hello " + "world")` or JS `__("Hello " + "world")` may have proven same cooked key but expression structure preserved; v15 JS extractor handles static literal concatenation, so don't claim extraction failure (VCP-46). Independent translated calls are different, not one merged key. No translation catalogue write or auto rewrite.
4. For embedded JS, preserve outer source identity and JSON mapping ID; translate exact inner raw boundaries to actual host; unsupported or synthetic boundary no actionable span. Unknown domain or missing mapping explicitly partial. Actual comment suppression and rule overlap owned P06/P16 and actions P17/P18. Parser source-local handles expire with capture, not persisted in index or exported diagnostics.

```mermaid
flowchart TD
    P["PythonFacts"] --> T["Translation facts projection"]
    J["JavaScriptFacts"] --> T
    E["Embedded JS with host map"] --> T
    T --> Calls["TranslationCall and message roles"]
    T --> Format["FormatExpression and segments"]
    Format --> Tokens["Decoded placeholder tokens and raw spans"]
    Calls --> Proof["Later P16 rule predicates"]
    Tokens --> Proof
```

**Worked examples:** Python `_('Hello {0}').format(name)` has one literal template, placeholder `0`, operand name; `'{{value}}'` escaped braces not named placeholder; f-string dynamic part has expression and conversion/spec, not fabricated translated key. `_("x") + _( "y")` two translation calls, cannot merge as single translated literal. JS `__("Hello " + "world")` structural split with static cooked key where proven; `__(\`Hello ${name}\`)` dynamic segment; `.format` or `frappe.msgprint` roles only when approved registry proves them. Assigned `message = "A"; if cond: message = dynamic; _(message)` not guaranteed literal A. `const __ = local; __("A")` not proven translator. A verified Client Script embedded string with escaped quotes before placeholder maps actual host characters, not inner byte offset. Validate exact tokens, spans, bound role, unknown provenance, tag and comment boundaries; no eval.

**Tests:** `test_facts_translations.py` named P04-C tests in the exact in-plan contract and acceptance sections plus routed P16-T61/62/65; assert percent/format/fstring/concat structure, assignment/branch shadow, JS template/tag/escape, placeholders escaped/named, raw binding and actual message arg spans, mapped JSON spans and parse counts unchanged. Keep P16 precise placeholder allowlists and exclusions (the exact in-plan contract and acceptance sections exact P16-A/B paths), selector provenance and VCP-46/47. Do not assert a diagnostic from fact provider or invent fix equivalence. Retain original translation extraction/runtime qualification gates; actual catalogue proof outside this package.

**Exit:** typed source-local translation/format facts using the same prepared sources and metadata; later rule decisions unaffected.

#### 9. WP-02.h — Compact contributions, shared prepared-source lifetime and MCP consumer parity (CRC)

This section implements only the approved WP-02 preparation and consumer migration obligations of CR-C, not durable SQLite transition. It is not optional cleanup. Current project memory risk comes from duplicate durable semantic fields, retaining full hooks/patch raw source, overlapping snapshots and MCP full-analysis dictionaries. Retire only after exact consumer parity; no backwards compatibility schema or parallel stores. Keep all 234 field-level CRC retention rows controlling (the exact in-plan contract and acceptance sections), not just the few samples below. No field removal without required parity; if existing consumer uncovered, stop affected removal and record exact reason. Prepare canonical contributions and read adapters in allowed paths; atomic persistence and final retirement at WP-04-A; cache management, prospective proof and LSP/MCP diagnostic switch in later owners.

##### 9.1 Inspect current producers and consumers

| Reference path / function | Actual evidence | Required target / reason |
|---|---|---|
| `bench_graph.py:_parse_file_payload` 1154–1249, `_symbols_from_py_summary` 1270–1325, Python summary paths 2520–2673 | Python payload contains overlapping fns/cls/wl and symbol_functions/classes; fixtures `records`, patches `text`; source digest reuse in places | canonical symbols and ordered metadata, compact references and exact identities, not duplicated rows |
| `dep_inspector.py:_deserialize_analysis`, `_analyze_module`, `resolve_indexed`, `resolve_symbol` | reconstructs full symbols and uses module_vars raw/value | shared canonical record access; on-demand exact RHS source, preserve public output |
| `schema_merger.py:_ensure_customization_cache`, `_extract_controller_methods`, `get_effective_doctype`; `schema_index.py:customization_targets`, `EditorSchemas.build` | decoded records and independent effective view caches; child/incoming indexes | ordered projected inputs + immutable unchanged shared fields, equivalent view and reverse edges |
| `hooks_evaluator.py:_find_hook_line`, `merge_indexed_hooks`; `bench_graph.py` hook payload/live overlay | raw text used to derive display locator | compute display locator producer-side and exact new provenance, no durable raw text |
| `bench_graph.py:parse_patches_txt` | raw text and set semantics | shared grammar and exact current source lookup, no text retained after cutover |
| `index.py:SnapshotMap.copy/_bucket` (13–56), `TextIndex`, `NameIndex` | existing copy-on-write buckets and indexes | historical source only; emit normalized per-source records, indexed query and reverse-lookup design; remove COW and resident search maps at WP-04-A |
| `mcp_protocol.py:118–119,150–192` `_py_index_cache`, `_js_index_cache`, `_file_signature`, `_get_cached_python`, `_get_cached_js` | per-path unbounded retained full analyses, disk stat identity | shared compact lookup + bounded exact prepared-source acquisition, preserve non-validation API |
| `mcp_protocol.py:756–795` reference search | scans sorted indexed Python/JS files; Python filters `doctype_arg` and optional `field_args`; JS currently matches DocType, does not apply same field filter | preserve exact existing public match/order/count/pagination including actual JS behavior; not permission to change semantics |

##### 9.2 Construct canonical contributions

1. **Python symbols.** Reuse root canonical `functions/classes` with actual function/method names, qualname, exact locations, parameter kind/default/annotation, return annotation, docs/decorators, whitelist/guest and coverage; class bases/method order. Derive repeated row path/app/endpoint dotted names and `has_exec` from proven top-level candidate (not patch validation). Preserve module imports/re-export and module-variable name/line plus locator. Move raw RHS and literal value to on-demand exact source acquisition, preserving `resolve_frappe_symbol` output or honest stale/unknown on failed currentness. Do not discard `calls_db_commit` or syntax flags until actual direct resolution/diagnostic parity established. Derive public tree/controller/endpoint views from same canonical record, not separate full adapter caches. No AST/native nodes or full raw source in durable projection. Existing `calls` retains c, dt, f, ff, l plus actual occurrence/provenance and completeness; hook accesses h,l,c,k,sym,dts,def,typ,app,expr; wrapper definitions q,i,p,l and candidates callee,pos,kw,line,col,symbol,expr. Preserve duplicate/order and positional holes. JavaScript compact reference records retain actual public call semantics and coverage; preserve asset paths. Do not normalize away source identities or dependent provenance.
2. **DocType/customization/report.** Keep normalized ordered DocType metadata and all consumed `DocTypeField` props, ordered links/permissions; actions/states conditional lazy only after actual public serialization parity. Share unchanged field records, copy only changed properties; preserve effective child and incoming edges, exact provenance, distinct scope and compressor output. Project Custom Field and Property Setter records by exact P24-CRC B2 field lists, original envelope, ordinal, present-key values (missing vs null), default target and merge order `(app rank,file path,record order)`. Retain non-custom record target hints used for invalidation. Unknown malformed fixture isn't empty valid collection; use exact captured raw source for fixture diagnostics. Do not delete other fields before approved field register and actual consumer proof. No new duplicate schema index or arbitrary lazy read.
3. **Hooks/patches.** Keep evaluated tracked values, ordered actual registrations, role/key/target, opaque facts, display usages, version/projection identity and producer-side location. Preserve old public display location when needed by same `_find_hook_line(code,target,context_key)` producer input, new diagnostic exact provenance from CST; don't conflate. `hook_usages` display limit not full coverage. Preserve `doc_events`, overrides, doctype assets/list/tree/calendar, fixtures, scheduler cron, permission hooks, unknown names, all source scopes and A03. Patch contribution retains all ordered grammar entries, identities/phase/suffix/positions/comments/unknown and digest; no raw text after coherent cutover. Guarded scaffold later acquires actual exact original text, never reconstruct entire file from compact contribution. Generic source/report SQL retains role/module/identity/coverage only as approved.
4. **Neutral envelope and identity.** Use same row canonical path, app, role, existing shared source revision, projection/parser/registry identity and coverage/contribution. P19-B exact v7 schema and codec control actual serialized names; do not invent another durable envelope or schema. No mixed old/new serialized rows or fallback; if v7 already released seek separately approved incompatible version. Stat hints not proof: exact digest of source including same-size/same-mtime edits. Capture expected digest and validate exact guarded read before on-demand source details. Negative dependencies and unknown coverage preserved. No live/candidate persistence, no raw protected content in issues. Do not change actual SQLite schema or eager diagnostics loading in WP-02.

##### 9.3 Consumer parity and bounded scan

Replace non-validation MCP full-analysis use with canonical reference projections only when coverage proves exact equivalent. Iterate captured index in same stable public order, use existing filter semantics, not "improved" filter behavior. For Python match DocType and optional field membership; JS match actual prior semantics including field-filter behavior; preserve totals/page slices and other result kinds/order. Uncovered textual/controller patterns in `find_field_usages` require authorized bounded source scan per B27, not dropping matches. Scan 64-source partitions, one cursor per query lease, acquire exact prepared source per required file and release before moving on, no whole-workspace AST materialization. Mark partial/unknown for unreadable/unproven coverage, no false complete. For symbol variable RHS, resolve exact locator against same captured source identity; on race return honest stale/unknown, not raw old result; no persistent RHS duplicate. Use shared effective views when equivalent (include_behavior distinction preserved); otherwise request-local specialized view. Do not change public non-validation session, tools, schemas or validation cancel semantics. Remove `_py_index_cache`/`_js_index_cache` only at coherent cutover after tests; never add another per-file full-analysis map. Old callers outside exact scope require targeted path admission before atomic retirement.

```mermaid
flowchart TD
    Query["Existing MCP reference query"] --> Pin["Authorized captured view / lease"]
    Pin --> Coverage{"Compact reference coverage proven?"}
    Coverage -->|Yes| Compact["Read shared compact occurrences"]
    Coverage -->|No| Scan["Bounded authorized exact-source partition"]
    Scan --> Prepare["Shared prepared source"]
    Prepare --> Release["Extract matches and release source"]
    Release --> Result["Existing normalized ordering and pagination"]
    Compact --> Result
    Result --> Close["Release lease on result / actual exit"]
```

##### 9.4 Memory, cancellation and invalidation

Retain existing Python 64 entries / nominal 1M source chars and JS eight entries as initial ceilings, not exact memory proof. No single oversize cold cache entry. Active capture/live strong refs separate from reusable cold cache; retain while real worker owns it; release on close, eviction, cancellation/actual exit. Registry-sensitive projection can change without syntax reparse. No holding 100k trees to fake one-parse counter; instrument actual index-stage vs validation-stage and eviction/reacquisition reason, forbid duplicate per capture/retained live revision. Use existing shared worker admission (4 CPU slots including expensive index/prepare/validation, noninteractive max 3 when LSP active) and B05 leases, no new parser pool. Cooperative checkpoints at partition/visitor boundaries target <=100ms; native parse <=2s measured separately, cannot force kill thread. No lock across user/network wait. Use bounded read transaction/capture leases under SIDX-01; no resident COW map or idle historical view; maintain accounting until actual exit. At later persistence boundary stream 64-source batches and one coherent read epoch, do not retain entire encoded+decoded+upsert arrays. Full memory/heap/RSS qualification in P22 and G03/G04/G11/G15; additional SIDX-01 structural memory and scaling targets at WP-07; no other unapproved ceiling. Exact resource table in section 11/the exact in-plan contract and acceptance sections.

**Concrete parity tests (synthetic examples are additions to existing oracles, not new identities).** CR-C-T01 compact Python/JS/hooks/patches/fixture projections round-trip; inspect payload lacks raw source/tree/full analysis and duplicated symbols only after cutover. CR-C-T02 canonical class/method/endpoint and signature/hover/definition output, aliases and package import ordering, exact locations/whitelist/docstrings. CR-C-T03 module var large literal returns exact raw/value on current source, source race unknown/stale and no stored raw RHS. CR-C-T04 base/custom/property setter order, missing/null, unknown property, child/incoming graph, permissions and compressor equal. CR-C-T05 unknown fixture records and invalidation targets retained; malformed explicit partial. CR-C-T06 repeated hook target with distinct key/occurrence and opaque/cron order, old navigation parity plus exact new spans, no guessed winner. CR-C-T07 duplicate phase/suffix/inline/live overlay/scaffold preserved, no text in durable rows only after storage cutover. CR-C-T08 repeat MCP references with/without field filter and pagination on LARGE/v15 corpus, identical normalized public result/total/order; track actual retained references and bounded scan count, no unbounded maps. CR-C-T09 field usage indexed plus textual/controller matches; preserve both, no false complete, release each full analysis. WP-02 admitted owner tests `test_bench_engine.py`, `test_registry_python_tree_and_hooks.py`, `test_static_analysis.py`, `test_mcp_server.py`, fact tests; other owners (`test_cache`, `test_performance`, `test_fix_cross_file`, TS) remain at later checkpoints. CR-C-T10 onward and deeper consumer Technical verification requirements preserved as applicable, not claimed complete from this preparation. Compare actual old/new normalized result against independent fixtures or recorded baseline, not a self-comparison of new output. No general audit. Exact later migration required before deletion of historical serialized fields.

**Exit:** canonical producer and authorized consumer parity ready, no new unbounded retention, exact remaining retirement/cutover list handed to WP-04-A. No v7 DB changes, cache maintenance or validation endpoint switch here. All conditional removals and proof conditions remain binding.

#### 10. WP-02.i — Fixtures, manifest and traceability inputs

The tests are part of the contract, not a list for the agent to postpone. Earlier sections specify actual behavior and test oracles. This slice assembles the approved exact upstream inputs and common test builders, and creates the traceability verifier without manufacturing entries for unimplemented later tests. All runtime execution in local development environment only.

##### 10.1 Preserve exact upstream source and test isolation

Copy the 27 bundled exact test-only files from `test-inputs/upstream/` to `python/tests/diagnostics/fixtures/upstream/`, preserving each relative path including `.github/workflows/ci.yml`, LICENSE and Makefile. Use the exact WP-02 path/hash allocation table below: verify each bundled input SHA-256 and byte length against `tracking/upstream-fixture-manifest.csv` before copying and each destination hash after copying; reject unexpected, missing or modified bytes. No archive extraction or external fetch is required. Do not execute the workflow, Makefile, or fixture Python/JS source; do not import fixture modules. Preserve comments, markers, indentation, newlines and YAML predicates. Do not ship these files in the VSIX or add Semgrep as a runtime dependency. If any input fails integrity, block the affected fixture, not substitute an Internet version. Preserve the exact 50 selector and 166 annotated source-case mapping in this plan and Plan 06; synthetic tests supplement rather than replace pinned upstream or R01–R14 runtime proof.

Create `python/tests/conftest.py` for test import/bootstrap only and `python/tests/diagnostics/conftest.py` for shared builders; preserve existing unittest support. Use unique temp Bench/app/site roots, actual authorized capture/index, no bench init, no project import, no external services, no Redis/db operations. Function-scoped mutable fixtures; session-scoped immutable bytes/registry/case definitions only. Recreate or reset engine/store/temp roots per test with verified cleanup. P21-A fixture recipe table (the exact in-plan contract and acceptance sections) includes schema_bench/hook_bench/Python/JS/JSON/patch, policy/capture/overlay, upstream_case/transport/worker/scale; implement only admitted builders, later service/transport/candidate-specific fixtures depend on owning packages. Do not create missing production service, benchmark generator or future test files just to satisfy fixture manifest. Use sentinel imports that would raise if executed, assert never executed. Reuse actual shared parsers and captures in fact tests, injected closed typed facts only for later isolated rule tests; cannot certify real parser parity from fake facts.

##### 10.2 Manifest and verification implementation

`fixtures/README.md` describes format, origin, exact SHA and license, synthetic vs upstream vs actual runtime. `fixtures/cases.json` strict closed schema P21-A §4 (example reproduced the exact in-plan contract and acceptance sections): stable family IDs, exact runner/node/parameter slugs, canonical branch/action identifiers and required gate names. The exact P21 D–F 1,011 family rows plus early infrastructure and additive amendments remain controlling (frozen 1,051 mandatory families in final baseline; no count changes). Build independent expected manifest from approved case definitions, not derived from current production registry or collected tests. Do not manufacture nodes for nonexistent tests or mark them pass: retain expected obligations in approved ledger; add realized mapping only for actual implemented tests, explicit missing/NOT_RUN otherwise, complete collection/execution proof at owning package. Include all upstream byte hashes and actual path vs logical oracle path. `runtime-contracts.json` records exact R01–R14 pinned evidence groups and status, no fake certificate from source fixture. Keep actual version, framework, platform and source hashes; unsupported or not run distinct, no blanket pass.

Implement `verify_traceability.py` as test-only verifier reading independent approved expected mapping and actual collection/results artifacts, not production registry, no runtime engine dependency. Validate closed schema, duplicate family/node/param, missing exact parameter IDs, branch/action/selector coverage and gate-specific results. Compare exact pytest node IDs to JUnit class/name through explicit mapping, no ambiguous substring. Node test titles retain exact family ID and existing approved names; use TAP actual results. Check required selected test collected **and executed**, skips/empty tests/swallowed error/missing node/unknown IDs not pass. Preserve raw logs, statuses NOT_RUN/PASS/FAIL/BLOCKED/NOT_APPLICABLE only explicit scope. Full traceability and runtime proof later WP-07, no duplicate audit now. Multi-owner P20 rows route to actual Python and host tests, not counted twice. Keep existing regression inventory P21-G/P02-B, preserve actual behavior despite changing internal scanner or diagnostic ID assertions. For new tests use source fixtures and independent expected offsets from known substring occurrence/explicit markers stripped before parse, count UTF-16 units independently; do not use production mapper as expected. Assertions on full typed evidence later at rule/transport level, in WP-02 assert actual facts/coverage/provenance and absence of unauthorized effects.

##### 10.3 Commands and evidence

Run only admitted focused tests in local test environment. Exact WP-02 command from authority is below. If a module not yet created by a later subtask, run current subset, retain remaining NOT_RUN; do not skip or rewrite expectations. Later service/runtime/host tests are not claimed executed here. Set approved environment import/bootstrap according to WP-00 handoff; don't install packages or run agent-host runtime tests.

```bash
python -m pytest python/tests/diagnostics/test_facts_hooks.py python/tests/diagnostics/test_facts_javascript.py python/tests/diagnostics/test_facts_json.py python/tests/diagnostics/test_facts_patches.py python/tests/diagnostics/test_facts_python.py python/tests/diagnostics/test_facts_translations.py python/tests/test_bench_engine.py python/tests/test_registry_python_tree_and_hooks.py python/tests/test_semantic_tokens.py python/tests/test_static_analysis.py python/tests/test_versioned_registry.py
```

For CRC reference tests additionally use admitted `python/tests/test_mcp_server.py` scoped cases. Exact named pytest invocations (e.g. `python -m pytest -q python/tests/diagnostics/test_facts_python.py::test_all_call_trailers_and_ordered_args`) after actual test implementation; full P21/P22 collection/result commands in later verification owner, not repeated per slice. Inspect actual exit and assertions, not merely collection; if no local development environment execution available provide exact command and mark verification pending. Run local tests and record results. Preserve unrelated code and avoid unnecessary dependency changes. WP-02 complete only once all applicable slices' conditions and owning evidence recorded; deferred later transport/runtime/cutover gates remain open and may block affected claims.

#### 11. Resource and verification boundaries for the whole checkpoint

| Contract | Enforced behavior / measurement |
|---|---|
| P03/P19 source max 2,000,000 UTF-8 bytes inclusive | Reject over-limit disk/live/snippet explicitly; no truncation or replacement decode; actual raw digest and current capture proof |
| P04/CRC/B28 Python 64 entries / nominal 1M chars, JS 8 | Reuse retained exact revision, no cold oversized item, active refs separate; measure RSS and actual heap/native objects; no new cap invented |
| P08 evaluator depth 16 / steps 5000; static re-export five hops | Count provenance work, uncertainty on limit, no arbitrary evaluation or false absence |
| P09/P13/P15 4,096 transfer steps, 128 tracked identities/function; 4,096 applicable container entries | Partial proof, no truncation as complete; keep rule-specific limits and predicates with owning rule |
| P10 controller 128 class identities / 4,096 merge operations | Explicit incomplete lookup, no fabricated effective class |
| P07 suggestions 64 DocType / 256 fields, at most 5 returned | Bounded captured authorized candidates, optional truncation; no auto-choice |
| B02/B03/B05 shared CPU, snapshots, query leases | 4 per-engine actual shared CPU slots, noninteractive <=3 with LSP active; active captures only, 8 non-diagnostic query leases/engine, max 4/external principal; release on actual exit |
| B26/B27 cancellation/scans | Cooperative target <=100ms check, native parse max 2s measured separately; 64-source partitions, one cursor/lease, no global source-count cap |
| P19/CRC later durable/prospective gates | 64-source batch, 1 MiB record / 2,048 observations, 512 MiB diagnostic payload per bench, actual currentness and reverse edges, no durable mixed schema; 64 sources/8 MiB candidate closure later |

Full authoritative resource rows B02,B03,B05,B25–28 are in the exact in-plan contract and acceptance sections; qualification workloads and gates remain frozen, NOT_RUN. Do not relax a limit for performance or increase it silently. No need to run 100k-source workload for every small parser unit; P22 measures LARGE/SMALL/LIMIT and prior scenario-specific variants separately once candidate coherent. Reuse exact approved runtime matrix, no environment-specific claim for native Windows/macOS. Preserve all seven blockers, 111 findings, 17 Technical verification requirements, P06-D deferral, FR-DT-006 blocked subcase, F021 missing original specification and VCP-specific gates; WP-02 preparation is not their closure.

#### 12. Completion and next checkpoint

Run parser, lookup and consumer-parity tests; record unresolved native or parity requirements.

---


### Interfaces and algorithms

Current amended predicates and schemas control. Implement shared dependencies in their owning tasks.

#### P04-analysis-context-and-parsers — operative technical contract

#### 1. Scope

P03 and P03-A are approved. P04 specifies source representation, parser selection, structural facts, conservative lexical resolution, recovery and provider ownership. Read the integral specifications:

- P04-A — Source coordinates and Python facts
- P04-B — JavaScript analysis and parser migration
- P04-C — JSON, patch, hook and translation facts

No canonical IDs, rule matching predicates, severity, quick-fix algorithms, wire schema or cache persistence format are assigned here. All later specifications must consume these contracts or request an explicit amendment. No source code changes, dependency installation or runtime tests are authorized.

#### 2. Parser decisions

| Language | Proposed single structural parser | Existing capability retained | Required change |
|---|---|---|---|
| Python | Parso, existing pinned 0.8.7 | `PythonSource`, grammar/cache, CST, symbol analysis | General call/assignment/context facts, strict version availability, scoped binding and recovery evidence |
| JavaScript | Tree-sitter JavaScript grammar via Python bindings | `JSScan`, registry-driven call/field/form/cursor projections | Replace token scanner and heuristic lexical analysis with shared syntax tree and structural visitor; do not keep old parser as fallback |
| JSON | Strict position-aware recursive-descent JSON parser in `facts/json.py` | Existing indexed schemas and Python JSON decoding semantics for literals | Parse captured source once; retain duplicate members and spans; controlled embedded JS |
| patches.txt | Deterministic line grammar in shared `frappe_engine/patches.py` | Indexed raw text, live buffers, dependency tracking | Replace set contract with ordered typed entries and sections |
| hooks.py | Same PythonSource CST | Static hook evaluator and merged hooks | Add source provenance and exact spans, not another evaluator |

Python selection is source-based: `python/requirements.txt` already pins Parso 0.8.7; `PythonSource.tree` and `.bindings` are shared with indexing and editor features. Python's existing independent syntax validation check is not a semantic fallback; P04-A explicitly removes the silent grammar substitution and distinguishes CPython syntax confirmation from CST coverage. The exact installed grammar/version support must pass feasibility tests, including PEP 695/701 and Python 3.11–3.14 as applicable.

JavaScript selection is a design proposal, not a demonstrated runtime dependency solution. The existing scanner loses comments, approximates lexical scopes and truncates chains at first call; the selected grammar provides structural syntax nodes and recovery without running a JS process. The grammar is an approximation to ECMAScript, not an oracle for every semantic early error. Package sources checked: [Python bindings documentation](https://tree-sitter.github.io/py-tree-sitter/), [JavaScript grammar package](https://pypi.org/project/tree-sitter-javascript/), [Parso 0.8.7 package](https://pypi.org/project/parso/0.8.7/). Do not assume wheel completeness from package metadata. P22 must approve compatible pins, native platform/ABI packaging and resource bounds. If feasibility fails, stop and request an architectural change; do not silently retain scanner or install into bench. P04-B specifies migration and feasibility acceptance.

#### 3. Source and fact contract

The P03 authorized captured source is the sole input. Define the following in `diagnostics/spans.py` and `diagnostics/models.py` (transport-neutral, Python 3.11 compatible; declarations describe design, not implementation):

```python
@dataclass(frozen=True, slots=True)
class SourceSpan:
    start: int  # absolute Unicode code-point offset inclusive
    end: int    # exclusive, start <= end <= len(text)

class FactStatus(Enum):
    COMPLETE = 'complete'
    PARTIAL = 'partial'
    UNAVAILABLE = 'unavailable'
    NOT_APPLICABLE = 'not_applicable'

@dataclass(frozen=True, slots=True)
class FactIssue:
    reason: str  # stable non-rule reason, see below
    span: SourceSpan | None

@dataclass(frozen=True, slots=True)
class FactResult(Generic[T]):
    status: FactStatus
    value: T | None
    issues: tuple[FactIssue, ...]
    uncertain_spans: tuple[SourceSpan, ...]
```

Use `typing.TypeVar`/`Generic`, not 3.12-only syntax. Spans belong to the containing captured source identity; an external target has its own identity and spans, never the caller's. A COMPLETE value may be empty. PARTIAL carries usable facts from proven regions; UNAVAILABLE and NOT_APPLICABLE have no value. An unknown individual binding is distinct from a failed whole provider. Required capability and affected candidates determine P05 rule coverage; partial evidence cannot be treated as complete absence. Issues: `syntax_recovery`, `unsupported_grammar`, `unsupported_construct`, `ambiguous_binding`, `dynamic_value`, `unmapped_embedded_span`, `budget_exhausted`, `provider_failed`, `metadata_unavailable`. Cancellation and stale capture are P03 terminal outcomes, not facts. Never put raw exception messages or protected content into issues.

#### 4. Provider dependency graph and access

Use a closed typed capability set in `context.py`, not stringly typed plugin discovery. Provider outputs and detailed fields are specified in the appendices. `facts.get(key)` is request-local, memoizes the `FactResult` including failure, and checks cancellation before work. P05 declares which capabilities each rule requires; do not implement independent parsers inside rules. The following is the complete proposed initial provider DAG (edges list prerequisites):

| Key | Output / owner | Dependencies | Applicability |
|---|---|---|---|
| SOURCE_MAP | SourceMap / `spans.py` | captured source | all supported inputs |
| PYTHON | PythonFacts / `facts/python.py` | SOURCE_MAP, shared PythonSource, captured registry | Python |
| JAVASCRIPT | JavaScriptFacts / `facts/javascript.py` | SOURCE_MAP, shared JSScan, captured registry | JS |
| JSON | JsonFacts / `facts/json.py` | SOURCE_MAP | JSON |
| EMBEDDED_JS | EmbeddedJsFacts / `facts/json.py` | JSON, shared JS parser, captured registry | recognized JSON fields only |
| PATCHES | PatchDocument / shared `patches.py` | SOURCE_MAP, captured text | patches.txt |
| HOOKS | HookFacts / `facts/hooks.py` | PYTHON, static hook evaluator, captured hook/symbol services | verified hooks.py context |
| TRANSLATIONS | TranslationFacts / `facts/translations.py` | PYTHON or JAVASCRIPT or EMBEDDED_JS according to language | Python, JS, eligible JSON |
| COMMENTS | tuple[CommentFact, ...] | PYTHON or JAVASCRIPT or PATCHES; JSON returns empty | all |

PATCHES is directly exposed by context; the reserved `facts/patches.py` is not needed unless later requirements add actual shared analysis, not a pass-through. No new source file outside P02 reservations is needed. No dependency edge from shared engine to diagnostics. Shared AST node positions remain in their parser-native coordinates or neutral root-model integer pairs; diagnostic adapters normalize them through `SourceMap`. P02 approved reservation does not force creation of unused files. External schema/symbol/hook/patch lookups use `ctx.lookups`, not another index. Their misses and uncertain states observe dependencies via P03 capture. Embedded JS uses the same parser on distinct decoded text slices; this is one preparation per distinct embedded source, not a second parser for the JSON root.

##### Memoization algorithm

1. Check source kind, capture and cancellation; determine actual language and path role without guessing from snippet text. For snippets explicit `python`, `javascript`, `json`, `patches` are accepted, with path-sensitive capabilities available only if verified context provided. A patch snippet can supply line structure without app ownership. Reject unsupported snippet languages, do not infer Python.
2. Fetch required capability once. Validate no cycle in declared DAG at service construction. Track active keys; unexpected re-entry is a design error isolated to affected provider/rules. Never block another thread on request-local facts.
3. Call prerequisite providers, propagate unavailable prerequisite reason where necessary; allow useful partial subset only where evidence is complete for that candidate. Build from captured text and shared immutable parser result. Do not mutate cached AST, scanner, symbol or schema records.
4. Freeze tuples and records before exposing; avoid copying whole workspace. Record actual lookups within request's dependency scope. Check cancellation before/after parser, at visitor batches and between external lookups. Resource limits P22; enforce limits with explicit incomplete coverage, not silent truncation.
5. Memoize once. A failed independent capability does not invalidate other capabilities. Release request-local references when context closes. P19 determines cache compatibility using parser versions, captured source and dependencies.

#### 5. Shared semantics and uncertainty

| Concept | Required meaning |
|---|---|
| `resolved` | Statically proven binding/constant/canonical path in the relevant lexical scope |
| `unbound` | No lexical declaration in a fully understood scope; language-defined globals/builtins may be identified explicitly |
| `shadowed` | A local declaration supersedes a framework/global name; not a canonical API |
| `unknown` | Dynamic value, ambiguous reachability, unsupported construct, unknown external context |
| `missing` | A completed authoritative metadata lookup establishes absence, not a synonym for unknown |

Separate lexical identity from framework registry alias mapping; a resolved syntactic name need not be a supported Frappe API. Keep raw spellings and qualified identity for downstream structural parity decisions. Do not treat arbitrary unimported dotted paths as imported modules; supported framework implicit globals are an explicit captured language environment, not generic canonicalization. No execution, dynamic import, eval, project module loading or live DB. Only bounded static literal decoding/evaluation already permitted under P03.

Recovery is not fallback. The chosen parser produces a recovered tree; ERROR/missing or malformed regions mark coverage incomplete. Independent complete subtrees may be analyzed when their scope and facts are proven. Unknown owner/control flow invalidates dependent facts even if a call subtree itself looks valid. No executable action from recovered or uncertain evidence. P05 determines required completeness for each rule; P17 handles action preconditions. Syntax issues remain separate from canonical rule IDs; P05 maps syntax findings. A valid program that parser cannot represent is a capability limitation, not a fabricated syntax error or successful clean result.

#### 6. File disposition and delivery boundary

| Path | Required disposition |
|---|---|
| `python/frappe_engine/python_source.py` | Extend grammar result, binding records and source cache; one tree |
| `python/frappe_engine/parso_analyzer.py` | General structural traversal plus existing registry and document projections |
| `python/frappe_engine/js_analyzer.py` | Single shared structural parser, replace scanner internals and migrate cursor/token consumers |
| `python/frappe_engine/models.py` | Extend neutral shared structures as needed, no diagnostics imports |
| `python/frappe_engine/hooks_evaluator.py` | Add source spans/provenance in existing evaluator |
| `python/frappe_engine/bench_graph.py` | Structured patches API and capture consistency; existing schema indexing retained |
| `python/frappe_engine/patches.py` | New shared parser and neutral entry models |
| `python/frappe_engine/diagnostics/context.py`, `models.py`, `spans.py`, `facts/` | Implement exact contracts in this package |
| `python/frappe_engine/semantic_tokens.py`, `python/lsp_server.py` | Migrate actual shared analyzer consumers; preserve cursor/hover/semantic behavior |
| dependency/build files | Conditional only, P22 pins and packaging decision |

No new runtime Semgrep, JS subprocess, parser per rule, compatibility wrappers or legacy scanner. Preserve existing unrelated files and behaviors from P02. Implement in the specified dependency order. Internal planning docs do not ship in final deliverables; final agent instructions include actual accepted contracts/recipes, not audit references.

#### 7. Acceptance and handoff

The appendices specify focused named tests and existing regression targets. Common tests in `python/tests/diagnostics/test_service.py`: `test_fact_dag_rejects_cycles`, `test_provider_memoizes_partial_and_failure`, `test_independent_provider_survives_failure`, `test_fact_lookup_cancellation_releases_context`, `test_snippet_path_role_is_not_inferred`, `test_same_capture_reuses_prepared_source`. Each uses deterministic instrumentation; no parser calls on denied inputs. P21 selects full fixture organization; P22 establishes native ABI/performance and exact pins. No tests have run in this planning phase.

| Decision | Proposed disposition |
|---|---|
| D04-01 | Absolute half-open code-point spans; parser-specific conversions only at preparation boundary; LSP wire conversion in adapter |
| D04-02 | Parso retained as sole Python structural parser; strict explicit grammar, independent syntax verification distinguished from recovery |
| D04-03 | Tree-sitter JavaScript selected subject to native ABI/package feasibility; atomic scanner replacement; no fallback |
| D04-04 | Strict position-aware JSON structural parse; eligible embedded JS only with reversible coordinates |
| D04-05 | Shared ordered patch grammar, replace set contract |
| D04-06 | Conservative lexical/flow evidence, unknown explicit, lazy typed fact DAG and no duplicate shared indexes |
| D04-07 | Partial analysis and no actions from uncertain syntax; retain independent provable facts |

E03/I00-04: proposed parser/facts/coordinates design, runtime feasibility open with P22. E10 JSON behavior scope is defined as a capability boundary, rule parity decisions in P16. P05 may proceed only on approval of P04 and appendices, defining canonical rule identities/registry contracts against these providers. P23 verifies approved contracts and P24 produces definitive standalone implementation instructions.

Master tracker

#### P04-A-python-and-source-coordinates — operative technical contract

#### 1. Existing evidence and intended change

| Actual source | Observed behavior | Required disposition |
|---|---|---|
| `python/frappe_engine/python_source.py:27–61` | `get_parso_grammar` substitutes default grammar on NotImplementedError; `_check_syntax` uses grammar issues and may use CPython compile/AST to avoid false syntax errors | Remove silent substitution for chosen grammar; separate syntactic validity from structural capability, retain static verifier with explicit scope |
| `python_source.py:112–267` | `Bindings` maps usage nodes to import paths/CST values; tracks scopes, some control-flow joins and mutable literal invalidation | Extend authoritative binding analysis; no second resolver inside diagnostics |
| `python_source.py:269–340` | lazy tree/bindings/syntax and bounded cache (64 entries/1M chars plus live weak refs) | Reuse; lock only preparation, no mutation by rules |
| `parso_analyzer.py:71–145` | `_safe_string_literal` has raw-string fallback on decode failure, `_arguments` collapses kwargs into dict | Provide strict decoded literal and ordered argument evidence; remove fabricated literal fallback for diagnostic evidence |
| `parso_analyzer.py:231–312` | `call_parts` sees first dotted call; decorators store text/booleans; params omit positional-only vs keyword-only | Extend full structural facts and preserve existing shared symbol projections |
| `parso_analyzer.py:360–405,875–1252` | registry-driven call analysis, doc methods, recursive traversal, hook and symbol facts | General facts in same shared traversal; don't make per-rule CST scans |
| `models.py:293–389,495–512` | SyntaxErrorInfo/ParamInfo/FunctionSymbol/FrappeCallSite/PythonFileAnalysis | Extend shared records where genuinely reusable; preserve index serialization via P19/P22 |
| `semantic_tokens.py:73–98` | Python columns converted to UTF-16 for single-line tokens, clamps spans | Reuse concept, strict diagnostic bounds; not a global rewrite of semantic tokens |

#### 2. Coordinates (`diagnostics/spans.py`)

Canonical units are Python `str` Unicode code points, not UTF-8 bytes, UTF-16 units, visual columns or grapheme clusters. `SourceSpan` is half-open. Source text is exactly captured text; preserve CRLF, lone CR and trailing newline; no normalization before indexing. Empty source has line 0 start 0, EOF is legal zero-width span. For CRLF, no actionable endpoint between CR and LF; use before pair or next line start. Lone CR and LF recognized as line terminators; other characters including U+2028/U+2029 remain code points (JS lexical terminators are handled by its parser independently). Python/JS parser-native line conventions must have their own native conversion adapter where they differ.

```python
class SourceMap:
    def __init__(self, text: str): ...
    def span(self, start: int, end: int) -> SourceSpan: ...
    def from_python_pos(self, line_1: int, column_cp: int) -> int: ...
    def from_utf8_offset(self, offset: int) -> int: ...
    def to_utf8_offset(self, offset: int) -> int: ...
    def to_position(self, offset: int, encoding: Literal['utf-8','utf-16','utf-32']) -> tuple[int,int]: ...
    def from_position(self, line_0: int, column: int, encoding: Literal['utf-8','utf-16','utf-32']) -> int: ...
    def slice(self, span: SourceSpan) -> str: ...
```

Construction: walk text once building line starts/content ends and parser-native line starts (Parso physical LF/CRLF conventions verified by test; if parser cannot represent lone CR without transformation, capability incomplete rather than invented coordinates). Build cumulative UTF-8 boundary offsets, ideally ASCII fast path and per-line lazy prefix tables; UTF-16 uses 1 unit for BMP scalar and 2 for astral scalar. Binary search line and byte boundaries; no decoding partial sequences. Validate ranges, negative/overrun columns and offsets splitting UTF-8 code point, UTF-16 pair or CRLF. Reject malformed unpaired surrogates at source preparation rather than silently replace them for byte parsing. Valid source spans may cover line breaks; wire endpoints must be representable. A parser recovery insertion uses zero-width span at verified insertion boundary, no fake `end = col+1` at EOF. Offsets from `ast` if used for syntax confirmation are UTF-8 byte columns, not Parso columns; SyntaxError offsets have their own tested mapping. Use `SourceMap` from diagnostic adapter for wire mapping; P20 negotiates encoding. Do not pass UTF-16 into CST calls. Existing unrelated editor APIs preserve their native units unless migrated atomically.

Examples (code-point offsets): `a😀b\r\nç` has length 6, `b` is [2,3), UTF-8 byte [5,6), UTF-16 line 0 columns [3,4); `ç` starts offset 5 at line 1 column 0. A decoded JSON literal maps through P04-C before converting to host wire ranges. No clamping invalid evidence to a different token. For exact fixes use token span with expected raw source, not line/column approximation.

#### 3. Python shared structural contracts

Use neutral records in root `models.py` for data consumed by editor/indexing, diagnostic-only material in `facts/python.py`. Shared records reference parser-native node handles only within a captured parsed source; never serialize handles to index/result. `NodeRef` in diagnostic facts is `(node_id: int, span: SourceSpan, kind: str, confidence: Literal['proven','recovered','unknown'])`; IDs assigned deterministic preorder per parse, not stable across source revisions. `node_id` indexes immutable CST view; `parent_id` and child order available, no mutation. Shared analyzer may retain native CST node identity instead of duplicate integer model; diagnostic projection builds normalized refs once. Fields below define required logical contents; reuse `FunctionSymbol`, `ParamInfo`, `FrappeCallSite` rather than duplicating existing fields where they meet exact semantics. Extend existing symbol models only for index/editor-relevant fields; request-only refs stay in facts.

| Record | Required fields and types |
|---|---|
| `BindingRef` | spelling:str, scope_id:int, declaration:NodeRef or None, state:resolved/unbound/shadowed/unknown, import_path:str or None, value_ref:NodeRef or None, provenance:tuple[NodeRef,...] |
| `ScopeFact` | id:int, kind:module/class/function/lambda/comprehension, parent:int or None, owner:NodeRef, declarations:tuple[BindingRef,...], uncertain:bool |
| `ArgumentFact` | kind:positional/keyword/star/double_star, name:str or None, name_ref:NodeRef or None, value:NodeRef, whole:NodeRef; ordered tuple preserves duplicates |
| `CallFact` | node:NodeRef, callee:NodeRef, raw_path:tuple[str,...] or None, binding:BindingRef or None, canonical_path:str or None, receiver:NodeRef or None, arguments:tuple[ArgumentFact,...], scope_id:int, owner_function:int or None, owner_class:int or None, expression_use:statement/assignment/return/condition/assert/argument/comprehension/other, enclosing_regions:tuple[int,...], complete:bool |
| `ParameterFact` | name:str, name_ref:NodeRef, kind:positional_only/positional_or_keyword/vararg/keyword_only/kwarg, annotation:NodeRef or None, default:NodeRef or None, whole:NodeRef |
| `DecoratorFact` | node:NodeRef, target:NodeRef, canonical_path:str or None, call_id:int or None; args via CallFact |
| `FunctionFact` | node, name_ref, scope_id, lexical_parent, owner_class, body:NodeRef, parameters:tuple[ParameterFact,...], decorators:tuple[DecoratorFact,...], async_flag:bool, return_annotation:NodeRef or None, owned_call_ids:tuple[int,...], owned_assignment_ids:tuple[int,...] |
| `ClassFact` | node, name_ref, scope_id, bases:tuple[NodeRef,...], methods:tuple[int,...], decorators:tuple[DecoratorFact,...] |
| `AssignmentFact` | node, targets:tuple[NodeRef,...], value:NodeRef or None, operator:str, scope_id, owner_function, enclosing_regions; ordered by source position |
| `RegionFact` | id, kind:if/elif/else/try/except/else/finally/for/while/with/comprehension/match/case, parent_id:int or None, body:NodeRef, header:NodeRef or None, owner_function, binding targets:tuple[NodeRef,...] |
| `LiteralFact` | node, literal_kind:string/bytes/number/bool/none/list/tuple/dict/set, decoded_value only when proven immutable scalar or bounded collection, raw spelling via source slice, components:tuple[NodeRef,...] |
| `DictEntryFact` | key:NodeRef or None, value:NodeRef, whole:NodeRef, kind:pair/unpack; source order, duplicates retained |
| `FormatFact` | node, form:fstring/percent/format_call/concat, template_parts:tuple[NodeRef,...], operands:tuple[NodeRef,...], interpolation metadata (conversion, spec, nesting) if present |
| `CommentFact` | span, text (captured comment token), kind:line/block, physical_line:int, host_language; no string literals |

`PythonFacts` contains immutable tuples of the above, `frappe_calls` (existing read-only FrappeCallSite projections plus link to CallFact), `syntax_issues`, and indexed queries `node(id)`, `calls_in(function_id)`, `binding_at(node_id)`, `regions_of(node_id)`, `literal_at(node_id)`, `dict_entries(node_id)`, `format_at(node_id)`. Queries return None/empty only with known coverage or explicit unknown result. For general node access retain CST instead of inventing a full AST mirror. Parameter/decorator/source reference fields are precise enough for hook signatures and endpoint checks; P08/P15 determine rule predicates.

#### 4. Extraction and ownership

1. `PythonSource` owns CST and `Bindings`; add read-only shared structural index populated once by an extended `parso_analyzer._analyze_source` traversal or fact-building visitor invoked as part of the same preparation. Do not parse again. Split reusable lexical/structural index from registry/schema-sensitive projection; index key is source text + selected Python grammar; projection additionally depends on path, captured registry and context. Existing `source.analysis` single-slot cache may be replaced with bounded read-only result ownership; never read it after another request mutates slot without local reference.
2. Visit scope headers in outer scope; function defaults, decorators and class bases are evaluated outside function body. Comprehension first iterable evaluated in outer scope; comprehension target/conditions/body have comprehension scope. Predeclare local names (including match/except/with/assignment expressions), parameters, imports, `global`/`nonlocal`; create body environments. Function/class definitions, lambdas and nested methods get separate owners; calls in nested functions do not count as parent body calls. Class lexical scope is not inherited by method body; handle closure binding ambiguity. Scope of function decorators/defaults is explicit, separate from body side effects.
3. Extract each `atom_expr` call trailer (including `await`, repeated calls, calls on call results, attributes/subscripts and parenthesized receivers). A chain `frappe.cache().get(key)` yields two calls and a receiver link, not just first call; `debounce()()` analogous. Do not assign canonical path to arbitrary receiver unless binding/type evidence proves it. Preserve raw path and receiver identity for structural requirements. Each call has exact callee, argument and whole spans.
4. Emit assignments (including augmented/annotated, destructuring and attribute targets), dictionaries/constructors' argument structures, control region boundaries, function ownership, import declarations and literal/format parts. Preserve source order, explicit writes and comment tokens (Parso leaf prefixes include whitespace/comments: tokenize comment trivia within prefix only, never scan literal bodies; if needed use Python tokenizer strictly for comments, not an alternate semantic parser). Record loop/try membership, condition and expression-use ancestry. P13 specifies persistence/control-flow predicates; no persistence or security judgment in provider.
5. Existing `_record_frappe_call`, document receiver inference and hook wrapper extraction use the same structural/binding facts where applicable, preserving registry-driven projections. Reuse `document_type`, `receiver_type`, `query_table_type`, `filter_nodes` and schema lookups. For old call flags (unsafe SQL, loop) remove rule-specific judgments after migrating callers to facts and rule logic; do not delete non-diagnostic fields used by unrelated consumers without ledger verification. Static resolution never executes project code.

#### 5. Binding and bounded flow

Extend `Bindings`, not separate diagnostic name-resolution engine. Resolve imports (`import frappe as f`, `from frappe import get_doc as g`, re-exports), qualified attributes, alias assignment and receiver identities at use; relative imports require captured module identity and static resolver. `global`/`nonlocal` refer to actual enclosing scope; unsupported constructs invalidate affected binding, not whole unrelated file. An unbound Python name is not a proven Frappe import; preserve raw name for later structural parity. Only explicitly modeled builtin names may be resolved as builtins in absence of a shadow. A future local assignment shadows earlier use within function even before assignment; never resolve from later writes. Do not infer module globals captured by function are immutable if rebound later or across unknown execution order; mark unknown except stable proven import/constant with no conflicting writes. For nested scopes closure values are conservative. For aliases of mutable objects, invalidate all known aliases on mutation or unknown escape; do not claim static dictionary contents after an unknown call.

Branch handling: at each if/try/match split, copy incoming binding environment; visit each possible path, join only equal proven value/identity if all reaching branches agree (include implicit no-op path). For loops include zero iterations and invalidate changed values on backedge unless provably invariant; no unbounded fixpoint. For `finally`, model post-join writes; unknown exception paths or control transfer mark affected binding unknown. Track separate owner/region facts so rule algorithms can choose bounded source-order checks or stronger proof; lexical order alone does not imply runtime dominance. Comprehensions, lambda, nested function and class scopes handled above. No general interprocedural execution, no arbitrary constant folding. For calls through a local alias or receiver, provide proof chain from declaration to use, not guessed API name. If exact branch unsupported return partial for affected region. Apply separate rule-specific policy to unknown values in P05/P07–P16.

#### 6. Incomplete source and syntax

Use Parso recovery once; collect error nodes/leaves and grammar issues. Unsupported requested grammar is UNAVAILABLE, not default grammar. Existing `_check_syntax` CPython confirmation is allowed only as independent *syntax verdict* for requested runtime-compatible grammar, not a source of semantic facts or substitute parser. It does not execute compiled code. If CPython accepts a construct Parso recovers incorrectly, mark structural region partial without false syntax diagnostic. If CPython cannot validate target grammar (e.g. newer interpreter version), report only trustworthy grammar errors, otherwise uncertainty. Verify actual grammar support across supported Python/bench versions in the compatible test environment before cutover. Don't claim modern syntax support from package version alone. Exact safe literal decoding (`ast.literal_eval` on bounded literal token only) returns unknown on failure; no raw quote stripping as decoded value. Recovery ranges, incomplete calls and unknown enclosing scopes disallow actionable evidence. Independent valid top-level siblings remain usable. Editor cursor completion may use incomplete CST hints but these never become proven semantic facts. No fallback detector.

#### 7. Verification

Retain existing `python/tests/test_semantic_tokens.py::test_one_parse_per_live_revision`, `test_registry_change_reuses_syntax_but_rechecks_alias`, `test_shadowed_dynamic_and_unrelated_methods`, `test_decorators_and_bound_document`, `test_bound_document_method_keeps_original_receiver`, `test_await_and_positional_orm_arguments`; `test_schema_and_validator.py::test_validator_rules_and_false_positive_guards`; `test_versioned_registry.py::test_signature_offsets_separators_and_nested_defaults`, `test_edge_cases_aliases_dynamic_args_immutability_malformed_versions_and_settings`. The inspected one-parse test verifies shared tree identity across eight concurrent requests, cache pressure from 80 unrelated files and exactly one parse per live revision; registry-change test forbids reparse while checking changed projection. Preserve these assertions. Named tests are source evidence, not executed results.

| New test path under `python/tests/diagnostics/` | Test and expected behavior |
|---|---|
| `test_spans.py` | `test_astral_crlf_utf8_utf16_roundtrip`: example §2; round trip every legal offset and reject invalid interior |
| same | `test_empty_eof_and_trailing_newline`, `test_multiline_span_preserves_raw_text`, `test_combining_mark_tab_and_lone_cr`, `test_invalid_span_never_clamped`, `test_unpaired_surrogate_rejected` |
| `test_facts_python.py` | `test_all_call_trailers_and_ordered_args`: nested cache call, call result, `*args`/`**kwargs`, duplicate raw kwargs all represented, invalid syntax marked |
| same | `test_function_owner_excludes_nested_and_defaults`: nested function calls excluded from parent owned body; decorator/default owner correct |
| same | `test_signature_kinds_and_exact_ranges`: `def f(a, /, b=1, *, c, **kw)` four kinds/spans |
| same | `test_alias_shadow_and_forward_local`, `test_nonlocal_global_class_and_comprehension`, `test_branch_join_unknown_and_mutable_alias_escape`: no fabricated canonical identity |
| same | `test_dict_entries_duplicate_and_unpack`, `test_format_parts_conversion_and_nested_spec`, `test_comment_trivia_not_strings` |
| same | `test_recovered_region_blocks_fix_evidence`, `test_unsupported_grammar_no_substitution`, `test_valid_syntax_unsupported_structure_is_partial`, `test_one_tree_across_index_editor_and_diagnostics` |
| same | `test_registry_change_reuses_structural_tree`, `test_cancel_and_budget_marks_affected_coverage`: no stale publication and no false clean result |

P21 adds actual fixtures and acceptance commands. P22 verifies grammar/host matrix and resource budgets. No tests executed.

Parent P04


Retained live revision/grammar tree must be shared across concurrent consumers and survive the existing 80-unrelated-file pressure regression. One parse per retained revision or request capture; registry-only change does not reparse compatible retained syntax. Distinct indexing lifecycle or justified eviction/reacquisition may parse again; instrument exact lifecycle/reason. No per-rule parsing or holding every tree in a 100,000-file bench solely to satisfy a counter.

#### CR22 — C30 confirmed insertion boundary

For the exact FR-SYS-001 branch/parser/error-kind pairs in P05 CR22, subject, primary and suppression are identical at a verified insertion boundary (including interior and EOF). Preserve equal endpoints through actual raw-host mapping, Unicode code points and UTF-16; reject synthetic/unmappable/split-escape/invalid boundaries rather than widening. No generic ordinary zero-width exception. Mandatory syntax remains review-only. Existing parser, coverage and coordinate proof rules remain mandatory.

#### P04-B-javascript-analysis — operative technical contract

#### 1. Existing implementation and constraints

`python/frappe_engine/js_analyzer.py` defines `_Tok`, `_tokenize_js`, `JSScan` and `scan_js`. `_tokenize_js` (lines 48–258) drops comment tokens, handles regex using token-context heuristics and splits templates into string tokens while scanning substitutions. `JSScan._chain` (304–309) reads identifier/member chains, `_bind_import` (311–334) records aliases, `_scan` (336–507) uses token/bracket environments and registry lookup to record selected calls. The visitor ignores general unknown calls. `_form_handlers` and `_record_call` (509–723) extract Frappe field, DocType, callable and handler facts. `scan_js` (737–751) shares a pinned live scan and an eight-entry bounded-by-input-size cache for canonical registry versions. `analyze_js` returns the existing `JSFileAnalysis` projection.

`extract_js_cursor_context` (764–854), `extract_js_hover_target` and `extract_js_call_at_position` consume tokens, pairs, call contexts and reference maps. `semantic_tokens.py` consumes `scan.references`; `lsp_server.py` uses `JSScan`, `scan_js`, `use_js_scan`, call/hover helpers and `scan.references`. Existing registry-driven completion, hover, semantic tokens, signature help and navigation must retain behavior. No unrelated editor redesign. Source-based conclusions only; tests have not been executed.

#### 2. Selection and feasibility gate

Select Tree-sitter JavaScript grammar (Python packages `tree-sitter`, `tree-sitter-javascript`) as the one proposed structural parser. Its native syntax tree can represent arbitrary calls, nested call results, object/member/assignment/lexical declarations, template substitutions, comments and recovered errors. The Python binding accepts UTF-8 input and provides byte positions. It is not a complete JS engine or guaranteed semantic syntax validator. Alternative of extending the token scanner would require recreating much of the language grammar and makes exact spans and recovery hard to trust. Node/TypeScript parser subprocess would add process lifecycle, IPC, duplicate caches and cross-process deployment complexity to the shared Python service. Neither alternative remains active after cutover.

API direction: construct a `Language` from the grammar package capsule and a `Parser` using that language, then parse UTF-8 source. Exact compatible version pins and invocation are verified in P22. See [binding documentation](https://tree-sitter.github.io/py-tree-sitter/) and [grammar package](https://pypi.org/project/tree-sitter-javascript/). Native wheel presence for a platform is not evidence of correct installation, import, ABI or runtime. Existing `noxfile.py` installs bundled dependencies into `bundled/libs` using `pip --target` (inspect current build before changing) and nox test sessions cover Python 3.11–3.14; `python/requirements.in`/`.txt` are the dependency inputs. A host-specific native build cannot be assumed portable to all extension hosts. P22 must choose supported platform-specific packaging including remote extension host architectures, and verify offline import from packaged bundle with no bench virtualenv writes. If not feasible, stop and obtain revised design approval before implementation; never deploy a scanner fallback, download binary at analysis time or assume universal VSIX portability. No exact pins or unsupported-platform policy approved here.

#### 3. Shared parser and projection contracts

Retain `js_analyzer.py` as owner of one shared JavaScript source preparation. Replace `_tokenize_js` and token-driven lexical scanner internals, not the existing public editor feature semantics. Proposed shared entrypoints:

```python
class JSScan:
    def __init__(self, code: str, file_path: str, registry: VersionedRegistry): ...
    # Read-only parsed source, lexical structure, existing JSFileAnalysis projection,
    # exact reference locations and editor query methods.

def scan_js(code: str, file_path: str = '<memory>', *, registry: VersionedRegistry | None = None) -> JSScan: ...
def analyze_js(code: str, file_path: str = '<memory>', *, registry: VersionedRegistry | None = None) -> JSFileAnalysis: ...
```

The retained names are functional shared services, not compatibility wrappers around an old implementation. The lower shared layer stores UTF-8 offset pairs, native nodes or neutral records; `facts/javascript.py` normalizes them to `NodeRef`/`SourceSpan` from P04-A. `JavaScriptFacts` contains the following immutable tuples and query indexes. Reuse common concepts from Python where shapes actually agree; do not force Python keyword argument or decorator types onto JS.

| Record | Required fields |
|---|---|
| `JsScope` | id:int, kind:program/function/block/class/catch/loop, owner:NodeRef, parent_id:int or None, lexical_declarations:tuple[JsBinding,...], uncertain:bool |
| `JsBinding` | name:str, declaration:NodeRef or None, scope_id:int, state:resolved/unbound/shadowed/unknown, canonical_path:str or None, value:NodeRef or None, provenance:tuple[NodeRef,...] |
| `JsReferenceFact` | node:NodeRef, role:read/write/property_key/member_name/declaration/label/import, binding:JsBinding or None, owner_function:int or None |
| `JsCallFact` | node, callee, receiver:NodeRef or None, raw_path:tuple[str,...] or None, canonical_path:str or None, binding:JsBinding or None, arguments:tuple[JsArgument,...], scope_id, owner_function, form_context:int or None, optional:bool, complete:bool |
| `JsArgument` | node:NodeRef, spread:bool, index:int; object members accessed separately |
| `JsFunctionFact` | node, name_ref:NodeRef or None, scope_id, lexical_parent, parameters:tuple[NodeRef,...], body:NodeRef, async_flag:bool, kind:function/arrow/method, owned_call_ids:tuple[int,...] |
| `JsAssignment` | node, targets:tuple[NodeRef,...], value:NodeRef or None, operator:str, declaration_kind:var/let/const or None, scope_id |
| `JsMember` | node, receiver:NodeRef, property_ref:NodeRef, property_name:str or None, computed:bool, optional:bool |
| `JsObjectMember` | whole:NodeRef, key:NodeRef or None, value:NodeRef, kind:pair/shorthand/method/spread/computed, decoded_key:str or None |
| `JsString` | node, kind:single/double/template, decoded_value:str or None, raw content span, segments:tuple[TemplateSegment,...], tagged:bool |
| `TemplateSegment` | kind:text/expression, node, decoded_text:str or None; expression node and raw boundaries retained; empty segments allowed |
| `JsFormContext` | registration_call_id:int, doctype_literal:NodeRef or None, resolved_doctype:str or None, handler_ref:NodeRef, function_id:int, form_binding:JsBinding or None, event_name:str or None, child context unknown unless resolved by existing metadata |
| `CommentFact` | span,text,kind,physical_line,host_language (same logical contract as P04-A) |

`JavaScriptFacts` exposes `node(id)`, `calls_in(function_id)`, `binding_at(node_id)`, `members_of(node_id)`, `object_members(node_id)`, `string_at(node_id)`, `form_at(node_id)`, `references_to(binding)` and `frappe_calls` with source-node links. Use native AST for uncommon expression shapes rather than duplicate every grammar node. Keep concatenation operator and operands accessible through node children. All structural refs are source-local and never serialized as diagnostics or stored on workspace index.

#### 4. Extraction algorithm and lexical resolution

1. Parse the exact captured text encoded UTF-8 once, with no grammar fallback and no source transformation. A parser instance is request/worker-owned or otherwise synchronized; do not share mutable Parser instances concurrently. Treat cached tree as immutable, never `.edit` a shared tree. Retain error/missing nodes, byte offsets and explicit recovery ranges. Normalize offsets using P04-A SourceMap, not byte columns as character columns.
2. Traverse AST declarations to establish scopes before resolving uses. Program imports, function parameters/hoisted `var` and function declarations, block-scoped `let`/`const`/class, catch variables, destructuring and loop bindings have correct owner. TDZ and hoisted but uninitialized declarations shadow outer/global names even if a use precedes their declaration. Named function expressions have private name scope. Distinguish object literals from lexical blocks; member keys, declaration targets, labels and strings are not variable reads. Class/method `this`, callbacks and arrow lexical `this` are not interchangeable; unknown receiver remains unknown.
3. Resolve imports from exactly supported module identity (existing scanner recognizes `frappe`); namespace, default, named import and destructuring aliases require known module/object proof. Preserve raw spelling for structural parity. `frappe`, `cur_frm`, `__`, `in_list` and other implicit globals may be identified only from the captured Frappe client environment and only when not shadowed. Maintain assignment state at use, conservative branch/loop/closure joins as in P04-A. Reassignment, unknown dynamic property or unknown mutation/escape invalidates affected aliases. Don't execute or resolve arbitrary module code. Record optional chains and computed members; resolve constant property only when proven, preserve dynamic expression as unknown.
4. Extract every call expression, including nested calls on returned functions and member receivers, not only registered APIs. Preserve ordered argument ASTs and object members incl. spreads, duplicates and computed keys. Form bindings are derived from actual recognized registry form registration and callback parameter identities; use existing form/DocType metadata lookup, not name alone. Renamed `form` callback parameter is a form binding; a shadowing inner `frm` is not. Child table row args, `cdt/cdn`, `frm.doc` and field references use actual existing registry rules. Diagnostics may not assume a replacement name from a conventional spelling.
5. Extract string token raw/decoded text, exact template segment nodes (including nested interpolation and escapes), tagged status, comments and string concatenation expressions. Decode recognized JS escapes without executing JS; preserve original quote/escape text and mark unsupported/invalid escape unknown. Template literals with substitutions are not scalar constants. Distinguish regex literal text from division operator and from comments. A comment token exists only in syntax trivia; comment-looking string/template/regex text does not suppress anything.
6. Build existing `JSFileAnalysis`, `JSReference`/semantic references, call contexts, field membership and form receiver projections from these facts using registry argument roles. The existing `_record_call` and `_form_handlers` business logic can be extracted/rewritten against tree structure; retain actual registry behavior for tombstoned APIs, filters and docfield roles. Do not parse token strings a second time for diagnostic checks. Update `extract_js_cursor_context`, `extract_js_hover_target`, `extract_js_call_at_position` to locate the smallest containing structural node/argument and reuse projections. At malformed/incomplete cursor, use recovered tree plus bounded local text for prefix display only, never a second lexical/semantic parser or fallback detector.

#### 5. Recovery, cache, integration and migration

- A tree with ERROR or MISSING nodes yields partial facts for affected subtree and scopes, even if root has no general exception. Independent calls in complete known scopes remain usable. AST grammar acceptance does not certify all JavaScript semantic early errors; report only trusted syntax findings, not invented errors. A parser failure or invalid UTF-8 encoding makes capability unavailable. No Node execution, alternate parser, or fallback old scanner.
- Cache syntax tree by source text and parser grammar/version identity; structural lexical index by source identity plus language environment if applicable. Registry/path-sensitive `JSScan` projection keyed additionally by path and actual registry identity, not requested version label alone. Reuse existing `use_js_scan` pin only when exact text, registry, grammar and path match. Keep bounds comparable to existing eight-entry cache until measured P22; don't pin all workspace trees indefinitely. Request-local facts are read-only references and normalized spans. On settings/registry change, preserve syntax tree if source/grammar unchanged and rebuild projection. P19 owns persisted compatibility identity.
- Migration boundary: introduce chosen parser in shared module and port registry-driven projections and cursor methods, adapt `semantic_tokens.py` and `lsp_server.py` consumers in one buildable atomic cutover. Delete old token scanner/delimiter-driven scope logic and obsolete maps that have no consumer. The old `_Tok` is not a public contract; if a lightweight leaf reference is useful use a new tree-derived immutable projection, not another tokenizer. P02-approved test and dependency file changes only; if an unlisted path needs change, obtain approval. P24 may sequence isolated parser feasibility before cutover; no dual active parser or legacy import alias.

#### 6. Tests and feasibility acceptance

Retain existing `test_semantic_tokens.py::test_js_shared_scan_and_scoped_values`, `test_js_arrow_shadowing_and_filter_values`, `test_form_fields_and_trigger_events`; `test_versioned_registry.py::test_js_spec_driven_cursor_contexts`, `test_js_completions_single_doctype_table_field_docfield_prop_and_lifecycle_delta`, `test_document_and_javascript_alias_lifecycle`, `test_native_signature_and_hover_dispatch`; `test_schema_and_validator.py::test_n_plus_one_unregistered_patch_suppression_and_js_call_checks`. The inspected `test_js_shared_scan_and_scoped_values` patches `_tokenize_js` and requires a single scan plus two canonical Frappe calls; move instrumentation to the selected parser and preserve the alias/field/callable assertions. `test_js_arrow_shadowing_and_filter_values` checks named imports, shadowed arrow parameters, renamed form parameter and foreign module negative cases. Migrate internal scanner assumptions only if needed; unrelated user-facing functionality must still pass.

| New path `python/tests/diagnostics/test_facts_javascript.py` | Required test behavior |
|---|---|
| `test_calls_on_call_results_and_optional_chain` | `debounce(fn, 1)()` yields both call sites, receiver link; optional/computed flags exact |
| `test_js_hoisting_tdz_and_block_shadow` | Before declaration, shadow is not global; object literal not a lexical block |
| `test_import_destructure_and_reassignment` | Alias of Frappe API resolves only until ambiguous write; unrelated import never resolves |
| `test_form_binding_identity_and_nested_shadow` | Renamed form parameter identified; inner shadow not eligible |
| `test_template_segments_nested_escapes_and_tag` | Preserve segment ranges, decoded text and nested expression boundaries |
| `test_regex_division_and_comment_tokens` | Comment-looking literals not comments; actual comments retained |
| `test_object_members_spreads_duplicates_and_computed` | Preserve ordered members and unknown key state |
| `test_recovery_uses_proven_siblings_only` | Broken subtree incomplete, independent complete sibling analyzable, no action evidence from recovery |
| `test_unicode_byte_ranges_roundtrip` | Emoji and combining characters before call and in template map exactly to original text |
| `test_one_js_tree_per_revision_across_consumers` | Count parse calls across completion/hover/tokens/validation; one parse for same text+grammar, changed registry recomputes projection only |
| `test_concurrent_parser_isolation_and_cache_bound` | Two captures never mutate shared trees or parser; cache bounded; cancellation no stale results |

P22 feasibility must verify Python 3.11–3.14 supported interpreter matrix, declared OS/arch and extension-host distribution including remote Linux, offline bundled import, ABI mismatch failure as explicit unavailable (no fallback), grammar feature/recovery corpus, packaging size and latency/peak-memory measurements. Verify syntax and editor regressions before enabling replacement. Exact package pins and release distribution strategy remain conditional on that gate. No installation or testing performed here.

Parent P04


Apply the same retained-revision or request-capture invariant as P04-A; legitimate separately measured indexing and eviction/reacquisition do not waive one shared parse for current consumers. Warm compatible cache reuse requires zero unnecessary reparse.

#### CR22 — C30 confirmed insertion boundary

#### P04-C-json-patches-hooks-translations — operative technical contract

#### 1. JSON: existing source and target ownership

`validator.py:_validate_json` (209–228) invokes `json.loads` and reports `JSONDecodeError` at approximate line/column; no source tree. `bench_graph.py:_parse_doctype_json` (630–705) extracts fields and metadata; file payloads for custom/fixture JSON store decoded records (1198–1205), live overlays do the same (2197–2205). `schema_merger.py` composes custom fields/property setters and effective schema. Existing `find_field_usages` code in `bench_graph.py` uses `fetch_from` and dependency-expression metadata; it is not a structural validator. Keep indexing and schema merger as authoritative shared metadata; no second schema index. New `diagnostics/facts/json.py` owns source-local positional JSON analysis, not a replacement of unrelated workspace indexing. One structural parse of each captured JSON source per request; existing stored metadata is read, not reparsed for each rule.

#### 2. Strict structural JSON parse contract

`parse_json_facts(text: str, source_map: SourceMap, *, cancellation: CancellationToken) -> FactResult[JsonFacts]`. It takes already-authorized captured source only. Define `JsonNode(id:int, kind:object/array/string/number/bool/null, span:SourceSpan, parent_id:int|None, value:immutable scalar|None, member_ids:tuple[int,...], element_ids:tuple[int,...])`; `JsonMember(id:int, parent_object_id:int, key_node_id:int, decoded_key:str, value_node_id:int, span:SourceSpan, occurrence:int)`; `JsonStringMapping(node_id:int, raw_content_span:SourceSpan, decoded:str, boundaries:tuple[int,...])`; `JsonFacts(root_id:int|None, nodes:tuple[JsonNode,...], members:tuple[JsonMember,...], strings:tuple[JsonStringMapping,...], syntax_issues:tuple[FactIssue,...])`. Query `node(id)`, `members_of(object_id, key=None)`, `elements_of(array_id)`, `decoded_string(node_id)`, `path_of(node_id)` returning typed key/index path plus occurrence index for duplicate properties. Duplicate members must never be collapsed in this parse. Metadata lookup may use merged schema but source candidate and range always come from captured raw JSON. Scalar `null` distinct from absent value.

Algorithm: iterative stack or bounded recursive descent over exact text; recognize only JSON whitespace (space/tab/CR/LF), structural punctuation, strings, JSON number grammar, true/false/null. Parse object key/value and comma delimiters, array sequence, single root and trailing whitespace. Reject comments, trailing comma, NaN/Infinity, unquoted keys, control characters in strings, invalid escapes and invalid number syntax; no JSON5/JSONC acceptance. Decode strings with strict escapes and surrogate-pair handling; implement single token decoder or use standard-library `json.loads` on validated scalar token, not full second parse. Number decoding must not silently overflow to infinity as a known value; preserve numeric spelling and bounded value or unknown. Duplicate keys are syntactically valid JSON, preserve all occurrences for rule-specific interpretation. Record each span and exact offending token/zero-width insertion. On structural error stop at first trustworthy syntax error, retain only completed independent nodes with valid ancestry as PARTIAL (no heuristic reparse or invented structure); do not issue a complete absence finding from malformed root. Never treat stale indexed schema as proof of current malformed source structure. Depth, node count, string length and time limits P22; over-budget explicit incomplete coverage. Cancellation checked while scanning. No automatic repairs here.

#### 3. Embedded expressions and reversible coordinates

Recognized JSON strings are not automatically code. Initial supported contexts:

| Parent context verified from raw document and/or captured metadata | Eligible value | Interpretation |
|---|---|---|
| DocType `fields[]` or verified Custom Field record | `depends_on`, `mandatory_depends_on`, `read_only_depends_on` string beginning exactly `eval:` | JS expression after prefix, no implicit evaluation |
| Verified Property Setter record targeting one of the above properties | `value` string beginning `eval:` | JS expression; owning DocType/field from record metadata if known |
| Verified Client Script record (direct exported record or fixture list) | `script` string | JS program; DocType context only if statically known |
| Same field contexts | `fetch_from` | Structured `link_field.target_field` reference, not JavaScript; validation P07 |
| Any other JSON | plain string | No embedded parsing; preserve scalar/structure facts for JSON rules |

Identity must be established using recognized indexed DocType/custom/fixture path kind and explicit record discriminator or known record envelope; a random object containing `script` is insufficient. For pathless JSON snippets, explicit unambiguous supported record shape may identify a Client Script (`doctype: 'Client Script'`); otherwise no guessed record context. A custom export structure that cannot be identified is unknown, not a claim of coverage. Server Script/Python, print formats/Jinja, generic text, labels/options or arbitrary `eval:` outside recognized field are not parsed by this provider. P16 determines precise upstream JSON rule applicability and explicit parity deviations; any broader supported field needs amendment, no silent dropping. No JSON expression autocomplete is in this implementation scope.

Use chosen shared JS parser on each distinct eligible decoded source. `EmbeddedJsUnit` holds `json_node_id`, `kind:expression|program`, `decoded_text`, `prefix_length`, `owner_doctype:str|None`, `outer_source_identity`, and mapping to original JSON `JsonStringMapping`; inner `JavaScriptFacts` remains scoped to this unit. For expression grammar, parse with synthetic parentheses only if necessary to disambiguate object/expression; record synthetic prefix/suffix separately, require exactly one expression root, reject extra statements; no finding or edit anchored to synthetic text. Actual user text is never rewritten for outer analysis. Existing JS parser remains sole grammar. Embedded facts use same captured registry/context, no separate workspace lookups/index.

Mapping: while decoding each literal build a boundary array length `len(decoded)+1` mapping decoded code-point boundary to raw source absolute boundary. Ordinary character advances one; escaped `\n`, `\"`, `\\`, `\uXXXX` advance raw escape length; a valid surrogate pair combines to one decoded scalar and consumes both escape sequences. Interior raw offsets within escape are not decoded boundaries. Disallow unpaired surrogates as embedded source; mark mapping/embedded capability unavailable (JSON grammar acceptance and scalar usability are separate). Mapping spans excludes opening/closing quotes. Inner parser byte offsets convert to decoded code-point offsets, subtract synthetic prefix then add removed `eval:` prefix count, map both boundaries to host. Example raw content `eval:doc.x == \"😀\"` yields escaped quotes mapped to their complete raw sequences; after `eval:` removal, diagnostic on decoded `doc.x` points at exact original characters. If inner span includes synthetic text or invalid boundary, no outer span/action; record explicit mapping issue. Edits must later re-encode replacement as JSON string content without altering unrelated escape sequences; P17/P18 own edit validation. Embedded comments are JS code inside a JSON string, not host JSON comments; P06 decides whether they can suppress embedded JS findings; never insert `#` or `//` comments into strict JSON syntax.

#### 4. Structured patches parser

Existing `bench_graph.py:2974–2990` `FrappeEngine.parse_patches_txt(app_name) -> set[str]` records `depend_on('patches', app_name)`, reads indexed live text, discards comments/sections and returns unique strings. `validator.py:_check_unregistered_patch` recognizes both dotted and `execute:{dotted}` strings. `lsp_server.py:_compute_code_actions` finds `[post_model_sync]` via substring and appends at end of file, which can put entry in wrong section. Existing `test_bench_engine.py::test_sqlite_v2_python_index_sites_patches_and_doctype_graph` checks live index and membership; `test_schema_and_validator.py::test_n_plus_one_unregistered_patch_suppression_and_js_call_checks` covers unregistered Python patch. Preserve useful registration behavior, replace old set and action text scanning.

Shared `python/frappe_engine/patches.py` owns neutral immutable contracts, offsets as code-point integer pairs (no import of diagnostic spans):

```python
@dataclass(frozen=True, slots=True)
class PatchEntry:
    kind: Literal['module', 'execute', 'invalid']
    raw_identifier: str
    module_path: str | None
    payload_state: Literal['proven_module', 'opaque_execute', 'malformed']
    section_index: int | None
    line_index: int
    start: int
    end: int
    identifier_start: int
    identifier_end: int
    comment_start: int | None
    comment_end: int | None

@dataclass(frozen=True, slots=True)
class PatchSection:
    name: str
    start: int
    end: int
    name_start: int
    name_end: int
    body_start: int
    body_end: int

@dataclass(frozen=True, slots=True)
class PatchDocument:
    sections: tuple[PatchSection, ...]
    entries: tuple[PatchEntry, ...]
    comments: tuple[tuple[int,int], ...]
    issues: tuple[PatchParseIssue, ...]
```

Add `PatchParseIssue(reason:str,start:int,end:int)` and `parse_patches_text(text: str) -> PatchDocument`. `FrappeEngine.parse_patches_txt(app_name)` now returns structured lookup status plus document (`PatchLookup` with `state:found/missing/unknown`, path, document or None); no compatibility `set` or `__contains__` shim. Call `depend_on('patches', app_name)` even on absence. Missing app or incomplete snapshot means unknown, verified absent file means missing; existing empty file is found with empty document. Read authorized captured indexed text (including live overlay) only, no disk reread bypass. Context directly exposes this shared parser output, adapts spans when producing findings. For `FileInput` on patches.txt parse actual captured source, not app lookup's possibly older text; snippet parses text with optional verified app context. For cross-file lookups use same `PatchDocument` and captured dependency identity.

Parsing recipe: walk physical lines preserving newline and absolute offsets; leading/trailing horizontal whitespace excluded from identifier span; blank/comment-only lines retained as gaps/comment spans; section header `[name]` records occurrence and exact name/body ranges; close previous section body at next header start or EOF. Track entries before first section (`None`), repeated and unrecognized headers separately; P11 decides legality/version applicability. For ordinary entries separate `#` comment and preserve raw identifier including internal spaces if malformed. Dotted module grammar identifier segments separated by `.`; no filesystem traversal, slash or code execution. `execute:` entries retain full payload and tag; extract `module_path` only if payload is exactly dotted module shape (existing registration recognition). Arbitrary execute expressions are opaque, never executed; for payload preserve `#` as raw until quote/comment semantics are proven, do not naively strip a `#` in a string. Mark opaque/unsupported classification explicitly and let P11 define framework version semantics and duplicate identity; don't claim invalid module for arbitrary execute code. Headers malformed (`[x`, extra trailing text) yield parse issue, do not attach following entries to falsely known section (clear active section until valid header). Preserve exact entries, no uniqueness filtering. Comments in plain module/header lines use actual comment boundaries, not generic regex over whole text. Insertion helper later consumes section body ranges (P18). No writes during parse.

#### 5. Hooks and translation facts

`hooks_evaluator.py:evaluate_hooks_text` (428–451) already calls `python_source(...).tree` and `_HooksEvaluator.evaluate_module`; evaluator bounds execution and records `OpaqueHookValue` on dynamic constructs. `merge_indexed_hooks` (906 onward) provides cross-app effective hooks and override history. `_find_hook_line` currently uses text matching; new source provenance must not rely on that for exact locations. Extend `_HooksEvaluator` to record per assignment/update statement source nodes and per nested key/value origin when statically evaluated; propagate provenance through bounded supported literal/variable merges. Do not run hooks, add a new evaluator or treat opaque values as absent. Keep existing merged hook behavior and records for editor/indexing. `facts/hooks.py` projects `HookFacts(assignments:tuple[HookAssignment,...], registrations:tuple[HookRegistration,...], opaque:tuple[OpaqueHookEvidence,...])`: assignment has name, key/name span, expression NodeRef, scope, operation, evaluated value status, source provenance; registration has hook name, key path (tuple of keys/indices), target expression span and decoded dotted path if known, app owner, effective-site status, target lookup handle or None. Opaque evidence has name, source span, reason. External registrations with no exact source evidence retain external identity and unknown span; never fabricate range in current file. Reuse captured `MergedHooks`, `DepInspector` and `FunctionSymbol`/parameter facts for resolved targets/signatures; record dependencies on positive and negative lookups. P08/P14 define actual allowed hooks/signatures/conflicts. `HOOKS` applies only in verified hooks context, not any file that declares similarly named variables.

`facts/translations.py` consumes Python/JS facts or embedded JS units, never parses independently. `TranslationFacts` contains tuple of `TranslationCall(node, function_binding, raw_function_name, first_argument:NodeRef|None, other_arguments:tuple[NodeRef,...], literal_ref:NodeRef|None, decoded_template:str|None, formatting_ref:NodeRef|None, source_domain:python/javascript/embedded_js, source_mapping_id:int|None)`; `FormatExpression(node, kind:percent/format/fstring/template/concat, operands:tuple[NodeRef,...], segments:tuple[Segment,...], placeholder_tokens:tuple[PlaceholderToken,...], static_value:str|None)`; `MessageArgument(call_id:int, callee_path:str|None, argument_ref:NodeRef, role_hint:str|None)`; `PlaceholderToken(raw_span:SourceSpan|None, decoded_start:int, decoded_end:int, spelling:str, kind:positional/named/automatic/escaped/unknown)`. Segment holds raw node and decoded static text or expression ref, conversion/spec if present. Provider records structural candidates and literal/placeholder evidence only; no rule predicate such as missing translation, incorrect format or placeholder-only. Parser recognizes escaped braces, numeric/named/automatic placeholders and `%` tokens without executing formatting. Unknown conversions or ambiguous literal origin mark relevant fields unknown. Message API role hints come from captured API metadata where available; later rule spec selects exact APIs/arguments. Preserve original raw name as well as lexical binding to allow exact upstream structural pattern where approved. Keep branch-dependent assigned value provenance; don't use later assignments or treat concatenation as static if any part dynamic. P16 defines rule selection, exclusions, combined identities and supported placeholder patterns. P17/P18 own rewrites and import edits.

#### 6. Tests and verification

| Path under `python/tests/diagnostics/` | Test and required result |
|---|---|
| `test_facts_json.py` | `test_nested_members_duplicate_keys_and_exact_ranges`: duplicate keys separate occurrences; nested fields and escaped names mapped |
| same | `test_strict_json_rejects_comments_trailing_comma_nonfinite`, `test_invalid_escape_and_eof`, `test_bounded_depth_and_cancellation` |
| same | `test_embedded_allowlist_rejects_arbitrary_string`, `test_eval_field_and_property_setter_context`, `test_client_script_record_and_unknown_owner`, `test_fetch_from_is_reference_not_js` |
| same | `test_embedded_escape_astral_and_synthetic_span_mapping`, `test_invalid_surrogate_no_embedded_analysis`, `test_distinct_units_share_selected_js_parser` |
| `test_facts_patches.py` | `test_order_duplicates_sections_and_comments`, `test_entries_before_section_and_repeated_unknown_headers`, `test_execute_opaque_not_run`, `test_crlf_and_eof_ranges`, `test_missing_vs_empty_vs_unknown`, `test_live_overlay_and_dependency_capture` |
| `test_facts_hooks.py` | `test_static_assignment_and_nested_key_provenance`, `test_opaque_hook_is_not_absent`, `test_external_registration_uses_own_identity`, `test_shared_cst_and_static_evaluator_once`, `test_symbol_signature_and_negative_dependency` |
| `test_facts_translations.py` | `test_python_percent_format_fstring_concat`, `test_assigned_value_shadow_and_branch_unknown`, `test_js_templates_tagged_escapes_and_concat`, `test_placeholders_escaped_and_named`, `test_message_argument_spans_and_raw_binding`, `test_embedded_translation_spans_map_to_json`, `test_translation_provider_does_not_reparse` |

Retain `test_schema_and_validator.py::test_fixtures_and_module_custom_json_precedence`, `test_schema_merger_cache_invalidates_on_live_fixture_and_hooks`, `test_validator_nested_filters_doctype_column_and_hooks_keys`; `test_registry_python_tree_and_hooks.py::test_hooks_validation_unknown_hook_events_scheduler_class_callable_and_assets`, `test_trace_direct_and_indirect_get_hooks_doctypes_and_app_differentiation`; `test_bench_engine.py::test_sqlite_v2_python_index_sites_patches_and_doctype_graph`; `test_semantic_tokens.py::test_unsaved_schema_fixture_controller_and_hook_updates`. Existing patch membership assertions migrate to explicit entries; preserve indexed and live behavior. Exact rule-level acceptance cases and path applicability are P07–P16/P21. No tests executed.

Parent P04

#### CR22 — C30 confirmed insertion boundary

#### P07-A-schema-lookup-and-reference-facts — operative technical contract

#### 1. Metadata lookup port

Extend existing P05 `AnalysisLookups` in `python/frappe_engine/diagnostics/context.py`; neutral immutable result records in `diagnostics/models.py`. Shared index coverage/fingerprint data belongs in root `models.py` / `schema_index.py`, never import diagnostics from shared modules. These are logical contracts, not additional parser models. Captured context supplies site, bench view, effective site view, authorization, index progress and API version; rules never choose another view. Existing `SchemaMerger` and `EditorSchemas` provide effective metadata; do not copy whole schemas per file.

```python
class SchemaState(StrEnum):
    PRESENT = 'present'
    ABSENT = 'absent'
    NOT_INSTALLED = 'not_installed'
    UNKNOWN = 'unknown'

@dataclass(frozen=True, slots=True)
class DocTypeLookup:
    state: SchemaState
    requested: str
    canonical: str | None
    app: str | None
    site: str | None
    reason: str
    issingle: bool | None
    istable: bool | None
    is_tree: bool | None
    is_submittable: bool | None
    fields_complete: bool
    definition: LocatedSpan | None

@dataclass(frozen=True, slots=True)
class FieldLookup:
    state: SchemaState             # PRESENT / ABSENT / UNKNOWN only
    doctype: str
    name: str
    kind: str | None              # DocField type or 'Standard' / 'Runtime'
    options: str | None
    origin: str | None
    definition: LocatedSpan | None
    reason: str

# Methods on AnalysisLookups, not a second registry:
def doctype(self, name: str) -> DocTypeLookup: ...
def field(self, doctype: str, name: str, *, role: FieldRole) -> FieldLookup: ...
def controller_doctypes(self, class_node: NodeRef) -> ControllerBinding: ...
def schema_role(self, record: NodeRef) -> SchemaOwner: ...
def similar_doctypes(self, name: str, *, limit: int = 5) -> tuple[str, ...]: ...
def similar_fields(self, doctype: str, name: str, *, role: FieldRole, limit: int = 5) -> tuple[str, ...]: ...
```

`ControllerBinding`: state `proven/unknown/not-controller`, tuple of canonical DocTypes (one or more for shared overrides), proof source and optional observed registration spans. `SchemaOwner`: state `proven/unknown/not-schema`, owning DocType, optional owning field, record kind `base/custom-field/property-setter`, exact owner span where available. No parser object in persisted evidence. `reason` on lookup: closed codes `found`, `absent-in-scope`, `site-app-missing`, `index-incomplete`, `site-membership-unknown`, `schema-incomplete`, `conflicting-definition`, `denied`, `dynamic`, `unsupported-version` as relevant. Never expose contents of denied dependency. Source-map and source identity for related spans obtained through authorized context only.

##### 1.1. Lookup algorithm and completeness

1. Use captured site scope when a verified active site is selected; otherwise bench static scope. `site_context.py:resolve_site_context()` distinguishes `site_config`, `site_apps`, `bench`. Only verified installed-app list is evidence of membership; do not treat bench-derived list as site installed list. Observe membership source revision. With an active site but unknown membership, positive indexed schema may support local field facts only when unambiguous; site-dependent conclusions are indeterminate. Do not use non-installed customization layers to make a missing-field conclusion for a site.
2. Use `BenchSnapshot.get_doctype()` exact name then existing normalized lookup (`strip().lower()`), only when normalized lookup unique. Multiple definitions/normalized collisions => UNKNOWN for affected name; do not let dict overwrite decide. Case-insensitive match preserves existing lookup behavior; do not create a separate spelling rule. Observe normalized queried name, successful canonical name, site scope and owner app, including misses. `NOT_INSTALLED` requires positive bench schema and verified absent app in selected site, with no alternative effective definition; unknown site or duplicate owners cannot establish this reason. If a site lists an unavailable app root, do not claim unrelated missing names until coverage permits it.
3. Reuse effective schema in captured `EditorSchemas` or the one authorized request-local `SchemaMerger` if preparation is required by the chosen view; not a fallback detector. Merge order remains base then Custom Fields then allowed Property Setters in app order as current merger; use existing coercion only when value valid, otherwise mark affected property unknown. A missing or malformed base/fixture/customization source cannot be silently treated as complete. Present unambiguous fields remain usable if missing contributors cannot change their relevant value/kind; affected facts unknown.
4. Add coverage metadata to index construction: per relevant app root enumerated completely, metadata files parsed successfully, discovered missing/unreadable/denied directories and relevant source change revisions; separate metadata readiness from Python symbol readiness. Track per-DocType customization completeness, including unknown-target invalid customization files as uncertainty for affected app scope. No extra directory walk per rule or request. Determine ABSENT only when all relevant indexed contributors in declared static scope are complete and unambiguous; single-app view lacking dependencies cannot establish absence outside known scope. A complete empty bench can establish absence only if actual eligible roots and metadata scan complete. Live database-only customizations are outside contract; messages always say indexed/effective static scope. If known unsynced live customization metadata exists, mark corresponding properties unknown. No DB query.
5. Field lookup: resolve canonical owner first; exact field key from effective schema; apply role-specific standard/child/tree/runtime handling below. On miss, ABSENT only if effective field membership complete. Field presence and kind may have different certainty: PRESENT with kind None when membership proven but setter may change type. Missing type flags remain None, not False. Declared defaults may be False only for a complete well-formed DocType record that legitimately omits flag; malformed boolean is unknown.
6. Observe negative dependency keys and relevant schema shape for every lookup, not just emitted findings. Reuse `depend_on` through migrated dependency_tracking; dependencies for site/bench names, app order, customization completeness, effective flags/types/options, child schema, hook module binding and registry identity. Cache per request by captured scope + canonical/name + role. No cross-request mutable lookup cache. `schema_index.py:EditorSchemas.build` fingerprint must include `is_submittable` (currently omitted), effective `fetch_from` and expression properties, relevant kind/options, membership/completeness and provenance changes; child changes propagate via table_parents. Capture link targets looked up independently, even if not in parent child table map. Update dependency signature ownership with P19; test changes in flags without field rename. Index change to missing/unknown must invalidate previously clean results. Use existing incremental reverse indexes; no all-file reparse for schema-only updates.

##### 1.2. Bounded suggestions

Use `FrappeEngine.search_doctypes` / existing `TextIndex` in captured scope as candidate source, not all-bench scan for each diagnostic. Limit candidates considered to 64 (bounded by search; exact/prefix and indexed fuzzy candidate retrieval if supported). Rank by `difflib.SequenceMatcher(None, query.casefold(), candidate.casefold(), autojunk=False).ratio()` descending, lexical canonical name ascending for ties, threshold 0.60, return at most five. For fields use only resolved effective owner including permitted standard fields; cap candidate scoring at 256 with deterministic index/order and mark suggestion truncation as optional, not validation failure. No automatic choose-first edit. Do not expose uninstalled or unauthorized names as ordinary typo suggestions. Missing app guidance is separate.

#### 2. Reference occurrence contracts

Add to existing prepared structural results, diagnostic-only projection in `diagnostics/facts/python.py`, `facts/javascript.py`, `facts/hooks.py`, `facts/json.py`. Extend root `FrappeCallSite` only for editor-shared data; do not build duplicate parser tree. Preserve parser-native bindings and semantic argument roles per P04. Shared normalized occurrence fields:

```python
class FieldRole(StrEnum):
    FIELD = 'field'
    PROJECTION = 'projection'
    FILTER = 'filter'
    FIELD_MAP = 'field-map'
    TABLE = 'table'
    CHILD_ROW = 'child-row'
    DOC_ATTRIBUTE = 'doc-attribute'
    DOC_METHOD = 'doc-method'
    EMBEDDED_DOC = 'embedded-doc'
    FIXTURE_FILTER = 'fixture-filter'
    SCHEMA_FETCH = 'schema-fetch'

@dataclass(frozen=True, slots=True)
class DocTypeReference:
    value: str | None              # None for relevant indeterminate reference
    role: str
    use_span: SourceSpan
    anchor: SourceSpan
    origin: SourceSpan | None
    proof: ProofOrigin

@dataclass(frozen=True, slots=True)
class FieldReference:
    owner: str | None
    name: str | None
    role: FieldRole
    use_span: SourceSpan
    anchor: SourceSpan
    parent_doctype: str | None
    table_field: str | None
    table_span: SourceSpan | None
    origin: SourceSpan | None
    proof: ProofOrigin
```

Unknown candidate uses `name=None` or `owner=None`; only reliable source span, no fabricated string. `origin` is local proof of constant alias, not a default action target. For source-recovered ambiguous node never mark exact; omit unavailable spans and report capability issue. Where expressions are qualified projection tokens, preserve full token span and exact component spans only if source map can prove offsets (including string escapes). The fact provider retains reference role and declared argument index/keyword; `CallFact` remains owner of call/argument data. Deduplicate duplicate extraction paths by `(role, owner, use_span, name)` in provider; rule groups by canonical semantic subject, not by name across file.

#### 3. Extraction algorithm: Python and JavaScript

1. Walk already prepared call/attribute facts once. Resolve canonical callee through P04 bindings; shadowed `frappe`, unknown local `get`, arbitrary objects and `qb.DocType(...).get` not assumed document. Proven Frappe global in supported framework context can work without explicit import if existing analysis contract establishes it; do not guess local shadow. Match exact `MethodSpec`/`JSMethodSpec` and version (aliases only registry-proven). Argument mapping uses `ArgSpec.resolve_node` semantics for supported positional/keyword/object-property roles with exact source occurrences. Duplicate/conflicting arguments or unknown spreads => affected reference indeterminate. No assumption that nth arbitrary string is a field. Version unknown: only independently established version-invariant roles (intersection of applicable registry definitions) are usable; otherwise incomplete per P06, not latest fallback.
2. `DOCTYPE` and `SINGLE_DOCTYPE` produce primary/secondary refs, including `primary_doctype=False` such as parent_doctype. `get_doc` dictionary document form: `doctype` member is target, other keys become field refs, never treat dictionary values as fieldnames. Unknown doctype expression blocks dependent checks; explicit snippet hint applies only when no explicit dynamic target and receiver/context role supports it. Document creation kwargs bind using actual signature; do not treat callable kwargs named `doctype` as ORM role. `DOCNAME` is never DocType unless separately structural Single comparison. Independent callable and schema role checks both run.
3. `FIELD`, `FIELDS`: literal string or supported literal sequence of strings; each entry occurrence distinct. `FIELD_VALUE_MAP`: field string or literal map keys only, never values. `FILTERS`: mapping keys; flat triple `[field, operator, value]`; qualified quadruple `[doctype, field, operator, value]`; list of supported triples/quadruples and nested maps only where registry argument accepts them. Resolve qualifier DocType separately and field against that target. Operator and value strings never fields. Unknown/dynamic map/spread affects completeness; keep independent known entries. Do not validate positional record name as filter. `ORDER` and other recognized structured field roles use only registry-defined field grammar; no SQL expression parsing here.
4. Python document receiver from existing `Bindings.receiver_type`, `SchemaMerger.document_bindings`, typed get_doc/new_doc/single result, resolved child row and verified event argument. JS `frappe.ui.form.on` registration creates enclosing form/child handler context with actual bound parameter name (not hardcoded `frm`), `cdt/cdn` only with proven binding; `frm.doc.<field>` and `doc.<field>` with proven owner are eligible. Direct member access only on proven document binding; do not flag a resolved method, known runtime attribute or dynamic property. Unknown non-field member classification is indeterminate, not fabricated field error. JS registered `frm` operations use actual receiver binding; form registration anchor owns DocType diagnostic, inherited handlers do not repeat it.
5. Table arguments: Python `append`, `extend`, `get_table_field_doctype`, `is_child_table_same`, `precision` parentfield, `update_child_table`, `validate_table_has_rows` per current `registry/py_doc.py`; JS `frm.set_df_property` table argument, `set_query` optional table argument, `clear_table`, `add_child` per `registry/js_apis.py`. Check only present literal table operand; function-valued optional `set_query` is not table reference. `get` / `getone` generic field use does not imply table requirement. Child rows from CHILD_ROW_DICT maps/lists, child filter dict in `doc.get(table, filters)` only when table proven, `precision(childfield,parentfield)` child field, JS `add_child` data map and child property APIs according to signature. Resolve child target via parent field kind/options and child `istable`; missing parent yields only parent missing, non-table yields DT-007 only for explicit table role, broken options owned by schema rule. Lookup child independently; never substitute parent schema. Proven child row returned from append/add_child propagates via P04 bindings.

##### 3.1. Field grammar and exemptions

- Standard fields from `registry/constants.py`: `name, owner, creation, modified, modified_by, docstatus, idx, _user_tags, _comments, _assign, _liked_by`. Accept in approved field-reference roles. Child-only `parent,parentfield,parenttype` require `istable=True`; tree-only `lft,rgt,old_parent` require `is_tree=True`; unknown flag => indeterminate. Runtime `doctype,flags,meta` and `__*` reserved pseudo-properties exempt only for document attribute/method or verified embedded document access, not query projection/filter. Onload keys are not schema fields. Standard/runtime fields used as explicit table operands are proven non-table.
- For projection strings: strip leading/trailing whitespace for analysis only. Accept `*` projection without field inference. Bare identifier exact field. Simple `child.field` resolves known child-table relationship; if parent field absent report missing parent token only when role proves table traversal, otherwise unsupported dotted SQL alias is indeterminate. `` `tabDocType`.field `` resolves explicit DocType qualifier against exact name; never remove arbitrary `tab...` text and validate against wrong owner. If projection qualifier not known/related, classify as unsupported query expression rather than asserting absence. Preserve existing false-positive guard for SQL expressions (`SUM(idx) as total`, function calls, wildcard, aliased or computed SQL expressions); do not treat aliases/expressions as literal fieldnames. No regex parser for SQL. Only simple literal field names and proven simple qualifications are in scope. Unsupported expression intentionally excluded, not clean proof of field presence. No general Link traversal unless role explicitly supports it; child-table path is not arbitrary linked-document traversal.
- Field values/field labels, comments, dict values, random string literals are not candidates. Do not infer case correction from schema names. Layout field names retained when role accepts form properties; do not claim DB column availability beyond this schema existence rule.

#### 4. Hook, fixture and embedded-expression extraction

- `HOOKS` capability supplies source-local evaluated registration occurrences, not merged effective hooks that would report another file's content. Enumerate supported registry `DOC_EVENTS`, `DOCTYPE_CLASS_MAP`, `DOCTYPE_CALLABLE_MAP`, `DOCTYPE_ASSET_MAP` keys and `DOCTYPE_LIST` values. Respect actual allowed wildcard (`doc_events` wildcard, other shapes only if registry proves wildcard valid); unknown/opaque keys and unresolved expansion are indeterminate. Do not scan arbitrary dictionary keys in hooks.py, target dotted paths, scheduler names or `override_whitelisted_methods` keys for DocTypes. Proven static indirect values retain their use/definition provenance and occurrence anchor; ambiguous origin yields no executable action. `fixtures`: string entry or dict `dt` (verified supported `doctype` alias only if actual contract supports it), extract DocType and static `filters` with same field grammar; fixture-filter owner is fixture target or explicit qualified override. Bare fixture entry has no filter candidate; unfiltered export owned by FR-FX-001/P11. Inactive/superseded assignment handling follows P04-C hook provenance, not global text search. P08/P11 share these facts.
- `EMBEDDED_JS`: approved P04-C allowlist only, exact `eval:` expression and verified Client Script program. For field expressions, bind `doc` to proven owning DocType/Custom Field record/Property Setter target; for script use structural form/receiver binding from JS provider. Recognize `doc.field` and `doc['field']` with constant key; shadowed `doc`, arbitrary JS string, unknown owner or computed key => no guessed field; indeterminate when relevant. Standard/runtime exemptions above. No execution, no Jinja expansion. Each `FieldReference` has mapped host source span and local embedded anchor; P06 local comment only within same embedded unit. Unmappable span => capability issue, no fabricated finding or edit.

#### 5. Production paths and sharing constraints

`diagnostics/context.py` memoizes the typed lookup port; `diagnostics/models.py` holds result/reference contracts; `schema_index.py`, `schema_merger.py`, root `models.py`, `bench_graph.py` add completeness/fingerprint observations to existing index lifecycle. `parso_analyzer.py`, `python_source.py`, `js_analyzer.py` extend P04 shared structural facts; `registry/` changes only verified argument role omissions/semantic metadata, no duplicate API tables. Facts modules project shared refs once. Rules never import `SchemaMerger` or read raw `BenchSnapshot`. All current completion, navigation, semantic token and schema graph consumers remain on shared services. Actual DB introspection, generic SQL analyzer, unrelated editor feature additions remain out of scope.

#### CR22 — Integrated exact DT-001/002/007 evidence (C05/C24)

#### 2. Common exact evidence and anchors (P05/P07 amendments)

The ten rows below replace all earlier generic/incomplete field summaries for these exact BranchRefs only. Field allowlists exhaustive; no generic optional inheritance. `reference_role` is the only role key for these ten producers (matching P07/P18/CR17); retire base `role` only for these schemas, not other subject kinds. `candidates:texts` only; reject candidate_names, role aliases, null, extra keys, mixed fields or wrong FieldKind. Use actual captured canonical owner for resolved fields, exact decoded authored missing DocType for DT-001, exact requested field component for DT-002/007 (case-sensitive). Optional values omitted, never invented. Strings obey existing P05/P22 bounds; no raw source bodies. Proof EXACT or independently RECOVERED_PROVEN; latter not executable. Mandatory syntax CONFIRMED_SYNTAX never used here.

Subject and primary equal the exact use occurrence (literal including delimiters, or reversible proven component span, identifier/member token); no full-call subject fallback for reference finding. When component cannot be mapped independently but full literal use and semantic component are proven, use actual full literal span for display/subject, never invent interior range or grant edit; if actual occurrence itself cannot be established, partial. Related origin only actual authorized source from same capture; never substitute for use or edit. Suppression span exact owning call/member or source-local registration/fixture entry starting at its actual token, not the alias definition or displayed field line. Embedded spans map both endpoints through the same unit before any transport. For member-only access use the complete proven member-access expression as suppression construct. Ordinary zero-width interior spans forbidden. Preserve P06 canonical group union and per-unit logical line semantics.

Discriminator empty unless multiple independent same-rule resolved targets share one physical subject span. For such group use stable semantic owner/target and role (not branch ID, severity, order, hash, source text or index). Exact serialization decision for this delta: `target:<N>:<target>:<reference_role>`, where N is Unicode-code-point length of exact canonical target/owner text in decimal without leading zeroes. Use exact requested decoded DocType for unresolved DT-001 target; use resolved owner for DT-002/007. Same target and role at one span dedups, distinct targets/roles retain identities. For same physical span representing two distinct field components on same owner, include field identity via `target:<N>:<target>:<reference_role>:field:<M>:<field>` for all independent component subjects in that group; only when necessary to preserve P07 independent violations. Bounds checked by P05/P22, no truncation or collision; inability to encode exact identity marks affected evidence incomplete. This concrete serialization is a representation choice under C05, not a new detector. P06 still selects final evidence only after suppression. Unknown dynamic values, missing prerequisite, inaccessible/denied metadata and unsupported relevant role never become a fabricated ABSENT match. Preserve P05 branch evaluation and dependency accounting.

#### 3. Exact branch allowlists and role mapping

| Rule | Branch | Kind | Reason | Required fields | Optional/conditional fields | Subject/primary/suppression | Specific providers | Closed correlation |
|---|---|---|---|---|---|---|---|---|
| FR-DT-001 | python-reference | doctype-reference | not-indexed; app-not-installed | doctype:text, reference_role:text, reason:text | candidates:texts (not-indexed only); app:text, site:text (both mandatory for app-not-installed, forbidden for not-indexed) | exact reference use; primary=same occurrence; suppression=actual owning call/registration; discriminator per §2 | replace-doctype; install-app | PYTHON. reference_role in {doctype, single-doctype, secondary-doctype, document-dict, qualified-filter}; role precedence and proof §3. Exact decoded target at independently bound occurrence, not record name. Qualified quadruple owner checked independently. Not-indexed vs app-not-installed mutually exclusive per §4. |
| FR-DT-001 | javascript-reference | doctype-reference | not-indexed; app-not-installed | doctype:text, reference_role:text, reason:text | candidates:texts (not-indexed only); app:text, site:text (both mandatory for app-not-installed, forbidden for not-indexed) | exact reference use; primary=same occurrence; suppression=actual owning call/registration; discriminator per §2 | replace-doctype; install-app | JAVASCRIPT. reference_role in {doctype, single-doctype, secondary-doctype, document-dict, qualified-filter, form-registration}; actual verified JS registry slot or form registration, not inherited handler repetition; document-dict only for proven supported document-object role. No embedded DT-001 branch. §3/4. |
| FR-DT-001 | hook-key | doctype-reference | not-indexed; app-not-installed | doctype:text, reference_role:text, reason:text | candidates:texts (not-indexed only); app:text, site:text (both mandatory for app-not-installed, forbidden for not-indexed) | exact source-local key/list member use; primary=same; suppression=owning registration; discriminator per §2 | replace-doctype; install-app | HOOKS, hooks-file. reference_role in {doc-events, doctype-class-map, doctype-callable-map, doctype-asset-map, doctype-list}; actual HookShape in current verified registry; only supported wildcard exempt. Static indirect use retains source-local provenance. No scheduler/whitelisted-target/arbitrary key. §3/4. |
| FR-DT-001 | fixture-doctype | doctype-reference | not-indexed; app-not-installed | doctype:text, reference_role:text, reason:text | candidates:texts (not-indexed only); app:text, site:text (both mandatory for app-not-installed, forbidden for not-indexed) | exact fixture target value occurrence; primary=same; suppression=owning entry/registration; discriminator per §2 | replace-doctype; install-app | HOOKS, hooks-file. reference_role in {fixture-string, fixture-dt, fixture-doctype}; latter only actual verified supported alias. No unrelated mapping key; verified ordered occurrence, opaque partial. §3/4. |
| FR-DT-002 | python-reference | field-reference | missing-field | doctype:text, field:text, reference_role:text, reason:text | child_doctype:text (only proven child relation); candidates:texts (same effective owner and role) | exact field use; primary=same occurrence; suppression=owning call/member/registration; discriminator per §2 | replace-field | PYTHON. reference_role in {field, projection, filter, field-map, table, child-row, doc-attribute, doc-method}. Doc-method only actual field operand, never method-name slot. Resolve actual owner independently; absent field proof §5. For projection/qualified filter use exact component if reversible; table operand missing stays DT-002, not DT-007. Child target independently verified. |
| FR-DT-002 | javascript-reference | field-reference | missing-field | doctype:text, field:text, reference_role:text, reason:text | child_doctype:text (only proven child relation); candidates:texts (same effective owner and role) | exact field use; primary=same occurrence; suppression=owning call/member/registration; discriminator per §2 | replace-field | JAVASCRIPT. reference_role in {field, projection, filter, field-map, table, child-row, doc-attribute, doc-method}; only roles actually proven by captured JS registry/receiver facts. Form context not based on variable spelling, cdt/cdn only proven child bindings; no arbitrary object property. §5. |
| FR-DT-002 | expression-reference | field-reference | missing-field | doctype:text, field:text, reference_role:text, reason:text | child_doctype:text (only proven child relation); candidates:texts (same effective owner and role) | exact host-mapped field use and local owning anchor mapped to root; discriminator per §2 | replace-field | EMBEDDED_JS, eligible-embedded-unit. Expression mode reference_role=embedded-doc for verified owner doc.field or doc[constant]; program mode (verified Client Script) same JS roles {field, projection, filter, field-map, table, child-row, doc-attribute, doc-method} as standalone, with actual bound owner. No new source domain or embedded DT-007. Unmappable required span partial. §5/6. |
| FR-DT-002 | fixture-filter | field-reference | missing-field | doctype:text, field:text, reference_role:text, reason:text | child_doctype:text (only proven child relation); candidates:texts (same effective owner and role) | exact filter key/field operand; primary=same; suppression=owning fixture registration; discriminator per §2 | replace-field | HOOKS, hooks-file. reference_role=fixture-filter; direct mapping key or supported filter field operand in actual fixture entry; explicit verified qualifier may change actual owner. No operator/value, unknown filter shape partial. §5. |
| FR-DT-007 | python-table-operation | field-reference | not-table-field | doctype:text, field:text, reference_role:text, reason:text, field_kind:text | candidates:texts (compatible same-owner table fields only); child_doctype forbidden for wrong-kind subject | exact table operand use; primary=same; suppression=owning call; discriminator per §2 | replace-field | PYTHON. reference_role=table only, PRESENT field with proven non-table kind. field_kind exact validated effective schema kind or Standard/Runtime per §5; no fabricated Data, no Table/Table MultiSelect, no missing/unknown. Candidate table and child proof kept separate, not subject child_doctype. Actual approved API table roles only, §7. |
| FR-DT-007 | javascript-table-operation | field-reference | not-table-field | doctype:text, field:text, reference_role:text, reason:text, field_kind:text | candidates:texts (compatible same-owner table fields only); child_doctype forbidden for wrong-kind subject | exact table operand use; primary=same; suppression=owning call; discriminator per §2 | replace-field | JAVASCRIPT. reference_role=table only, PRESENT field with proven non-table kind. field_kind exact validated effective schema kind or Standard/Runtime per §5; no fabricated Data, no Table/Table MultiSelect, no missing/unknown. Candidate table and child proof kept separate, not subject child_doctype. Actual approved API table roles only, §7. |

##### 3.1 DocType role vocabulary

The following labels are selected closed normalized evidence codes for the existing approved extraction, not extra registry roles or API aliases. P07-A DocTypeReference.role is currently text; define its closed projection using this table. Verify actual version-applicable signature, binding and occurrence before mapping. Where multiple extraction paths represent the same occurrence, select the most specific applicable role below (form registration, document object, qualified filter, secondary, Single, ordinary); do not create two representations of the same proof. Hook/fixture roles come from actual registered shape/entry and are disjoint.

| Role | Exact existing predicate/role mapping |
|---|---|
| doctype | Verified primary ordinary ArgRole.DOCTYPE slot, positional/keyword/object property as actually supported. |
| single-doctype | Verified primary ArgRole.SINGLE_DOCTYPE slot; existence checked separately from Single type mismatch. |
| secondary-doctype | Verified registry DocType or Single DocType argument marked nonprimary, e.g. parent_doctype/reference_doctype; retain applicable Single constraint in candidate proof. |
| document-dict | Actual supported document object doctype member (P07-A document-form extraction); JS only if existing registry-backed document object is supported; not arbitrary object property. |
| qualified-filter | Explicit DocType element of supported qualified quadruple in recognized filter slot. |
| form-registration | Actual verified JS frappe.ui.form.on registration target; once at registration. |
| doc-events | HookShape.DOC_EVENTS key, wildcard only if allowed. |
| doctype-class-map | HookShape.DOCTYPE_CLASS_MAP key. |
| doctype-callable-map | HookShape.DOCTYPE_CALLABLE_MAP key. |
| doctype-asset-map | HookShape.DOCTYPE_ASSET_MAP key. |
| doctype-list | HookShape.DOCTYPE_LIST entry (not a mapping key by spelling). |
| fixture-string | Literal fixture-list entry. |
| fixture-dt | Actual fixture dict dt member value. |
| fixture-doctype | Actual supported fixture dict doctype alias value, only verified by applicable contract. |

No inferred DocType from DOCNAME, unknown receiver or dynamic target. Qualified projection syntax follows P07-A: verified exact supported qualifier is used for field ownership, unsupported/unrelated SQL alias remains excluded/indeterminate, no new speculative DT-001 rule. Verify source-local evaluated hook registration, not merged unrelated-file evidence. In JS use verified structural form target, never spelling `frm`. No secondary or Single role inferred from spelling. P06-A domains unchanged.

##### 3.2 FieldRole mapping

Retain P07-A enum values without aliases: field, projection, filter, field-map, table, child-row, doc-attribute, doc-method, embedded-doc, fixture-filter, schema-fetch. Only allowed branch subsets in table above; schema-fetch belongs to DT-003, not these ten. `field` direct registry field role; `projection` approved field-list/projection/recognized simple ORDER field grammar, not SQL parsing or every FIELDS operand (form field-list is actual field role); `filter` explicit mapping key, supported triple/quadruple field or approved child-filter; `field-map` keys of FIELD_VALUE_MAP and verified document creation/field-value maps, not values; `table` explicit TABLE_FIELD operand or proven parent component of child traversal, DT-007 only actual operation requiring table per §7; `child-row` proven child-row payload keys/child field role incl precision childfield; `doc-attribute` proven document member access; `doc-method` verified document method's actual field operand where P07-A document runtime exemptions apply (never DOC_METHOD method-name argument); `embedded-doc` expression-mode verified doc property; `fixture-filter` verified fixture filter field. Where more specific role applies, retain it (table, child-row, fixture-filter, embedded-doc before generic field/map; explicit projection and filter before field; document method/attribute only for that role, not all framework calls). For child document returned from append/add_child and other proven child bindings, resolved child owner retained even if role is field, doc-method or doc-attribute. Exact role is derived from actual operand semantics and cannot be chosen to gain a runtime exemption. If role not proven, do not emit speculative evidence. No expansion of supported registry or field grammar.

#### 4. DT-001 reason and suggestion correlations (C24)

| Lookup state | Match / fields | Required proof |
|---|---|---|
| PRESENT | no DT-001 | Unambiguous captured effective positive; unique normalized match per P07-A. |
| ABSENT | not-indexed; app/site forbidden; candidates optional | Complete relevant authorized static metadata and membership/scope coverage, no conflicting definition. |
| NOT_INSTALLED | app-not-installed; app and site required together; candidates forbidden | Positive bench schema, unique actual owner app, verified selected site membership excludes app, no alternative effective definition. |
| UNKNOWN | partial or unavailable as P05 | Incomplete index, unresolved membership, conflicting owners, uncertain binding/metadata; never absent by default. |

A bench-static view can prove absence in its declared complete scope, but cannot claim an app is not installed. SiteContext.source=bench is not installed-app proof. Positive local field facts only under P07-A unambiguous relevant completeness; do not merge uninstalled customization layers. No live DB completeness claim. App/site text exact authorized canonical identifiers verified by context, not user-controlled command text or guessed app names. `candidates` optional ordered nonempty unique exact canonical visible names max five; 64 candidate scoring bound, SequenceMatcher(casefold, autojunk=False), threshold .60, descending score then lexical canonical name; existing authorized effective index and role compatibility. Omit no eligible candidate or unavailable optional search. No inactive app exposure, no auto choose-first. Suggestion completeness does not change proven absence. For app-not-installed suggestions never substitute for membership.

#### 5. DT-002 and DT-007 field owner/kind correlations

P07-A lookup state must be PRESENT for effective owner, and field lookup independently ABSENT for missing-field (membership complete for requested field). Known absent/uninstalled owner means prerequisite inapplicable; unknown owner partial. Case-sensitive field key, role-specific standard fields, child/tree flags and runtime exemptions retained. Standard `name,owner,creation,modified,modified_by,docstatus,idx,_user_tags,_comments,_assign,_liked_by`; child `parent,parentfield,parenttype` only proven istable; tree `lft,rgt,old_parent` only proven is_tree; unknown relevant flag incomplete. Runtime `doctype,flags,meta,__*` only actual doc role, not query projection/filter; onload keys not schema fields. No inferred SQL, alias, record-name or value fields. P07-A exact simple projections/qualifications remain; preserve whitespace/quoting and no unsupported expression absence. Known parent missing => parent field occurrence only; proven non-table => DT-007 only for explicit table operation; malformed table options owned by DT-003, not invented child or wrong-kind evidence. For valid child traversal, actual child DocType resolved independently, missing field against that child, doctype equals canonical child owner; optional child_doctype exactly that same child identity only when actual relation/binding proved (not an alternate parent, suggestion or field options guess). Direct lookup on child owner without relation proof can omit child_doctype. `field_kind` is forbidden in every FR-DT-002/missing-field schema: neither required nor optional, even if text-typed or null. Reject evidence containing that key; do not strip it or substitute an expected type, parent kind or candidate kind. This authorized CR24 A01 representation refinement preserves the existing ABSENT predicate. No executable action needs a missing field kind. If independent actual PRESENT kind is proven, the missing-field predicate cannot simultaneously hold.

For DT-007 field_kind is required: exact actual `FieldLookup.kind` from PRESENT proven effective field, or exact `Standard` / `Runtime` for proven pseudo-field per P07-A. A dependent value domain, not a frozen list of every historical Frappe DocField type: accept only exact validated kind for that captured field and version, nonempty, not Table or Table MultiSelect; no arbitrary free string, malformed metadata or fallback `Data`. When kind unknown, partial. Source model fieldtype is string and approved P07-A kind contract is schema-dependent; fixed guessed enum would silently narrow supported custom/version-specific types. Table kind known but missing child target does not match. No child_doctype for wrong-kind subject; candidate child target is separate current lookup. `candidates` optional ordered nonempty unique canonical field keys <=5, 256 scored bound, deterministic same-owner ranking threshold .60 and lexical tie, role eligibility; for DT-007 only Table/Table MultiSelect with usable authorized child schema and existing row keys compatible when present, otherwise omit candidate. Never suggest parent fields for child owner or switch owner. Field type/projection requirements for exact role verified from actual current metadata; no inferred column availability. No extra registry fallback. Shared policy action cannot waive prerequisites.

#### 6. Embedded field occurrence and coordinate handling

Only P04-C eligible units, not arbitrary JSON text. Expression mode uses verified owner DocType/Custom Field/Property Setter and actual unshadowed doc binding, ordinary member or constant bracket property. Program mode only verified Client Script with actual JS form/receiver context; no blanket doc binding. Preserve all approved JS role cases under expression-reference, not separate JS source branch. No embedded DT-007 producer introduced. Exact unit/root identities, actual source use plus suppression mapping, reject synthetic spans, split surrogate, CRLF interior, partial escape endpoints or unknown owner. Exact mapped component edits only if reversible; otherwise whole literal display with no fabricated component edit. P18 reverse map selected slice, encode once into actual JSON host, preserve prefix and unrelated escapes; reparse host and same unit under prospective overlay. Ordinary strict JSON does not accept inline comments.

#### 7. Explicit table-operation role

Python: exact verified TABLE_FIELD slots in P07-A and captured py_doc.py for append, extend, get_table_field_doctype, is_child_table_same, precision parentfield, update_child_table, validate_table_has_rows. Use actual semantic receiver/parent binding, not arbitrary same-named method. JS: verified form set_df_property table argument, set_query optional table operand, clear_table, add_child from current registry. Function-valued set_query optional argument is not a table. Generic get/getone is not explicit table requirement. Known missing operand emits DT-002 `table`; known non-table emits DT-007; present table clean for DT-007, child schema validated independently where needed. A missing table field must not create child-row findings; a table with broken options remains DT-003 on actual schema source only. Unknown table kind does not create not-table-field. Preserve independent standard/runtime table non-kind detection. No automatic schema edits or child-target guesses.

#### P08-A-hook-facts-and-resolution — operative technical contract

#### 1. Ownership and migration

Reuse `python/frappe_engine/hooks_evaluator.py:_HooksEvaluator`, `evaluate_hooks_text`, `merge_indexed_hooks`, `bench_graph.py:_hooks_payload`, `_prepare_live_contribution`, `_set_merged_hooks`, `hook_index.py:HookTraceIndex`, `dep_inspector.py:DepInspector`, `schema_merger.py:SchemaMerger`. Extend neutral shared records in root `models.py`; diagnostic projections and typed lookup results belong in `diagnostics/facts/hooks.py`, `diagnostics/models.py`, `diagnostics/context.py`. No shared service imports diagnostics. Remove `_find_hook_line` and validator `_line_for` from hook registration location construction; no textual target searches. Cursor completion helper `extract_hooks_cursor_context` remains editor-owned and is not a diagnostic parser. Existing traced hook calls and wrapper indexes remain the source of custom hook recognition. No new index scan per request. Do not import or execute app Python, even to inspect signatures, decorators or class inheritance.

#### 2. Static evaluation contract

Extend existing evaluator result to immutable `HookEvaluation` with `values`, `assignments`, `registrations`, `opaque`, `completeness` (per hook and key prefix). Replace tuple return consistently across all callers, including `_summarize_hooks_py_text`, `_hooks_payload`, schema and test consumers; no old wrapper. `HookAssignment`/`HookRegistration`/`OpaqueHookEvidence` are the P04-C contracts; use the following refinements:

```python
# Neutral shared records use absolute code-point offsets (start/end),
# converted to SourceSpan by diagnostic projection; no diagnostics import.
@dataclass(frozen=True, slots=True)
class RegistrationOrigin:
    assignment_start: int
    assignment_end: int
    use_start: int
    use_end: int
    literal_start: int | None
    literal_end: int | None
    key_path: tuple[str | int, ...]
    exact: bool

@dataclass(frozen=True, slots=True)
class EvaluatedRegistration:
    hook: str
    key_path: tuple[str | int, ...]
    role: str  # doctype-key/event-key/schedule-key/python-target/original/asset
    value: str | None
    origin: RegistrationOrigin
    certainty: str  # proven/unknown
```

The result also carries originating app/path and captured source digest, not parser nodes in disk payloads. Use P04 SourceMap at projection; related source references require authorized captured identity. The evaluator may keep nodes during request-local analysis only. `assignments` keeps top-level assignment name, operation, exact lhs/rhs/statement ranges and known/dynamic status; also collect structural assignment candidates for HK-015 outside runtime evaluation (including nested class bodies, see P08-B). `registrations` represent effective final statically proven occurrences, not every dead overwritten value. Distinguish use occurrence from literal provenance when variable interpolation/alias used; literal origin is optional and never automatically editable.

Extend `_eval_stmt`, `_eval_expr_stmt`, `_eval_mutating_call`, `_eval_expr` and collection construction to carry origins in lockstep with existing literal values. Preserve supported strings, list/tuple/dict literals, static names, concatenation, supported fstrings, version aliases, `+=`, subscript assignment, `.update`, `.append`, `.extend`, `.setdefault`; never execute any call other than emulating these explicitly supported operations on evaluator-owned values. Dictionary update replaces only overwritten keys, list append/extend retains separate indices; setdefault leaves existing origin unchanged; repeated assignment invalidates previous effective entries. Aliases of mutable values must share evaluator-local provenance or become unknown if mutation cannot be tracked. Unsupported alias escape, conditional mutation, dynamic assignment, malformed nested key/shape or exhausted budget marks affected key prefix unknown; an unknown later write must not leave an earlier value marked proven. An exact later unconditional replacement can restore certainty for that prefix. Never mark unobserved branches absent. Keep existing bounds MAX_EVAL_DEPTH=16/MAX_EVAL_STEPS=5000, count provenance work as part of bounded evaluation, check cancellation, no recursive unbounded key flattening. No second independent evaluator. Nested local definitions do not themselves mutate module hooks; if invoked through opaque code which could mutate exported hooks, record affected unknown scope, not guessed registrations. Opaque records only for recognized/traced hook names or verified hook-related mutations, not arbitrary helper values. Syntax recovery may retain independent exact facts per P04; no executable actions on recovered evidence.

`_hooks_payload` stores serialized provenance, completeness, values and existing hook usages under the current index version; live overlays use identical extraction. Reuse prepared CST/evaluation matching source digest, app version, parser and registry identity. Index and diagnostic requests must not evaluate the same captured revision twice when the exact payload is available. Pathless contextual snippet may evaluate its own source, but never overwrite a real indexed app registration. Use same evaluator for snippet and file. Registry changes affecting tracked names/shape invalidate affected hook contributions; no legacy payload migration. `_set_merged_hooks` builds existing controller bindings and document event reverse associations from proven registrations, not guessed text; keep `SchemaMerger` behavior and `get_doctype_hooks` consumers intact. Extend existing merged data to include mixin contributions separately from replacement chains. Preserve existing app order for editor display, but diagnostic claims about installed apps require verified membership and order.

#### 3. Shape-driven extraction (one traversal)

| Captured registry HookShape | Extracted occurrence roles |
|---|---|
| DOC_EVENTS | DocType key (allow `*`), event key, each scalar/list/tuple target |
| DOCTYPE_CLASS_MAP | DocType key, each target; class expected; mixins distinct from replacement |
| WHITELISTED_OVERRIDE_MAP | original dotted key plus each replacement, both callable expected |
| DOCTYPE_CALLABLE_MAP | DocType key, each target |
| DOCTYPE_ASSET_MAP | DocType key, each app-package-relative asset |
| SCHEDULER_EVENTS | frequency key, cron expression keys under `cron`, each target; cron expression is not frequency |
| CALLABLE | scalar/list/tuple targets |
| DOCTYPE_LIST / FIXTURES | DocType references and fixture data for P07/P11 only |
| METADATA and other non-target shapes | no invented dotted references; HK-010 uses names, not string values |

For malformed shape or dynamic content, mark affected candidates indeterminate; do not introduce a new shape-error identity. Preserve each occurrence, including repeated values at different list indices. Static strings used as non-hook helper variables are not target occurrences. `override_doctype_class` and `override_whitelisted_methods` list-valued maps: keep every element for target checks; for conflict chain use the last effective entry per app in declared order if the shape is verified as ordered; if version-specific handling of list values is not proven, keep declarations and conflict presence but mark effective winner unknown. This is a proposed clarification, not a claim about all Frappe versions. Preserve existing scalar behavior. `extend_doctype_class` accumulation is not replacement conflict. Do not treat a missing/removed hook as an available hook for signature/kind validation; API-001 owns proven unavailability; local structural upstream HK-015 still applies independently.

#### 4. Lookup ports

Extend P05 `AnalysisLookups` and P07 schema ports, request-local and memoized by captured scope + name + expected lookup type. Add:

```python
class HookLookupState(StrEnum):
    PRESENT = 'present'
    ABSENT = 'absent'
    UNKNOWN = 'unknown'

@dataclass(frozen=True, slots=True)
class HookSymbolLookup:
    state: HookLookupState
    requested: str
    canonical: str | None
    kind: str | None  # function/method/class/module/variable/binary-unknown
    signature: tuple[ParameterFact, ...] | None
    callable_mode: str | None  # function/static/class-bound/instance-unbound/unknown
    whitelisted: bool | None
    location: LocatedSpan | None
    reason: str

def hook_symbol(self, target: str) -> HookSymbolLookup: ...
def hook_asset(self, app: str, relative_path: str) -> HookAssetLookup: ...
def hook_name(self, name: str, role: str) -> HookNameLookup: ...
def override_chain(self, hook: str, key: str) -> HookChainLookup: ...
```

`HookAssetLookup` has state, normalized app-relative path, reason, optional authorized location. `HookNameLookup` has state `available/unavailable/deprecated/absent/unknown`, optional approved replacement, provenance `registry/traced/requested-contract`, certainty of version. `HookChainLookup` contains state `complete/partial/unavailable`, tuple of captured proven registrations ordered by verified site app order (each app, target, source identity and optional exact range), winner if known, reason. Do not return mutable engine or index objects. `ParameterFact` reuses P04 kinds, not current `ParamInfo.kind` (only positional/vararg/kwarg). Missing signature is None, not empty tuple. Only a proven zero-parameter signature is empty. Capture known decorators and method binding; drop implicit class parameter only for proven class-bound method. Do not drop `self` for a method referenced on a class without binding an instance. Unresolved decorator wrappers, runtime assignment of callable, binary symbols or ambiguous inheritance produce unknown for affected facts, not a false negative whitelist or signature.

##### 4.1 Symbol resolution

Reuse `DepInspector.resolve_symbol` static module and re-export traversal, never execute `__init__.py` (existing regression). Extend results with completeness, exact source location, P04 signature kinds, decorator provenance and binding mode. Resolve exact dotted Python identifiers without fuzzy matching; invalid static target strings (empty, spaces in segments, no module qualification) are proven invalid-path for HK-001, no resolver call. Do not strip significant whitespace to make invalid input valid. Authorized captured app/external module roots only. Record dependencies on all attempted dotted prefixes, imports, module source identity, symbol signature/whitelist/exports, relevant membership and negative module/symbol keys. Existing five-hop re-export depth bound remains; cycle/depth, parse failure, denied root, incomplete index, dynamic module `__getattr__`, ambiguous export or unknown inherited method => UNKNOWN. A present module is a resolved noncallable kind, not a missing symbol. ABSENT requires complete authorized relevant root and export evidence; missing dependency package whose installation cannot be established is UNKNOWN. Binary symbols currently reported as found without proof of export: retain opaque presence for navigation but diagnostic lookup UNKNOWN unless independently proven. For known indexed app excluded from verified site, use ABSENT in selected-site scope with reason `target-app-not-installed` only if no legitimate alternative resolution; a source app not installed can still receive local diagnostics in bench-scoped validation, no installed-site claim. No broad scan or Python import to prove absence.

##### 4.2 Assets

Match current DOCTYPE_ASSET_MAP semantics: resolve relative to app package `<app-root>/<app-name>/`, not repository root; use captured `app_assets` and completeness. Accept `/` separator, normalize backslash only as existing asset convention; reject absolute paths (including drive/UNC), `..` segments, URLs, empty values as outside supported app-relative shape, report only proven invalid relative path at local literal (reason `invalid-asset-path`); never read them. No direct `os.path.isfile` fallback, no traversal/symlink escapes; denied/unreadable or unindexed root => UNKNOWN, not missing. Index positive and negative normalized paths and completeness, update on create/delete/rename. Known asset exists => clean. For asset forms not covered by DOCTYPE_ASSET_MAP (e.g. external include URLs) do not apply this rule. No automatic file creation.

##### 4.3 Name metadata

Use captured exact registry for known version, registry removed hook/doc-event/scheduler maps and deprecation applicability. Known removed/unavailable => API-001, never HK-005/010/011/012. Known deprecated available => HK-012. Unsupported/clamped version => unknown version-dependent conclusions, as P06. Use `HookTraceIndex.traces` as positive evidence of custom consumed hooks, not a self-fulfilling union of a hook's own registration; known from another verified consumer is valid. Unknown custom hook name warning requires complete relevant trace catalogue and exact registry; preserve private/helper exclusions from validator with scope-aware use analysis (P08-B). No unknown-name assertion just because current snapshot is empty. `on_social_login` is explicitly requested but absent from supplied `registry/hooks.py`: add a declarative requested-contract callable shape for signature analysis/recognition, with unknown introduction/removal metadata. Do not fabricate a version range or claim runtime availability. P09/P21 must verify framework invocation metadata; requested contract remains enforced when registration and target signature are proven, independent of version availability conclusions.

#### 5. Cross-app chains and dependencies

`merge_indexed_hooks` currently traverses `discovery.app_order`, records only scalar override strings and resolves line numbers with text searches. Extend its existing override chains with occurrence provenance and per-key completeness. Add key-level reverse dependencies to existing hook index/bench snapshot, not second global index: `(site scope, hook kind, exact target key)` -> existing registered source identities and observed negative lookups. Preserve `doc_events` ordered accumulation and schema reverse associations. `SiteContext.source == site_config/site_apps` is verified membership per P07; `bench` list is not evidence of installed apps. Verify complete roots for listed apps, observe order, known source versions, opaque contributions and negative key dependencies. Known two distinct installed apps with proven registrations suffice to prove conflict even if third app opaque; effective winner unknown if relevant later contribution unknown. If membership unknown, no installed conflict claim. For current file buffer use matching live indexed contribution or replace only that app's matching key contributions request-locally; do not merge old disk and new buffer as two apps. Other app overlays use captured view. Snippets may compare only when verified context identifies real owning registration and explicitly modeled replacement, otherwise conflict unavailable. Invalidate only affected chain observers on edit, removal, app membership/order change, target symbol change or opaque completeness change; no all-bench reparse. Keep stale-result gate P03 and effective policy identity P06-C. Unrelated apps' diagnostic enablement/suppression never alters shared chain membership.


**Open proof condition A03:** Define membership independently of order in lookup before HK-008. Existing conflict predicate and schemas unchanged; never infer winner or order. Continue unrelated hooks/facts.

### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/requirements.in` | Exact Tree-sitter pair in local test/development dependency inputs; no unrelated upgrade. |
| `python/tests/requirements.txt` | Regenerate exact locked local test/development pair for supported local cell; preserve other pins. |
| `python/lsp_common/native_bundle.py` | Create shared installed native bootstrap; exact P22 manifest, origin/version/ABI verification and typed unavailable; no installed fallback. |
| `python/lsp_server.py` | Call shared native bootstrap before frappe_engine parser import; preserve other transport. |
| `python/mcp_stdio.py` | Call same bootstrap before frappe_engine import; standalone only; no duplicate engine/parser. |
| `python/tests/diagnostics/test_facts_python.py` | Original named infrastructure assertion test_all_call_trailers_and_ordered_args; exact source oracle, test-only.; Original named infrastructure assertion test_function_owner_excludes_nested_and_defaults; exact source oracle, test-only.; Original named infrastructure assertion test_signature_kinds_and_exact_ranges; exact source oracle, test-only.; Original named infrastructure assertion test_alias_shadow_and_forward_local; exact source oracle, test-only.; Original named infrastructure assertion test_nonlocal_global_class_and_comprehension; exact source oracle, test-only.; Original named infrastructure assertion test_branch_join_unknown_and_mutable_alias_escape; exact source oracle, test-only.; Original named infrastructure assertion test_dict_entries_duplicate_and_unpack; exact source oracle, test-only.; Original named infrastructure assertion test_format_parts_conversion_and_nested_spec; exact source oracle, test-only.; Original named infrastructure assertion test_comment_trivia_not_strings; exact source oracle, test-only.; Original named infrastructure assertion test_recovered_region_blocks_fix_evidence; exact source oracle, test-only.; Original named infrastructure assertion test_unsupported_grammar_no_substitution; exact source oracle, test-only.; Original named infrastructure assertion test_valid_syntax_unsupported_structure_is_partial; exact source oracle, test-only.; Original named infrastructure assertion test_registry_change_reuses_structural_tree; exact source oracle, test-only.; Original named infrastructure assertion test_cancel_and_budget_marks_affected_coverage; exact source oracle, test-only. |
| `python/tests/diagnostics/test_facts_javascript.py` | Original named infrastructure assertion test_calls_on_call_results_and_optional_chain; exact source oracle, test-only.; Original named infrastructure assertion test_js_hoisting_tdz_and_block_shadow; exact source oracle, test-only.; Original named infrastructure assertion test_import_destructure_and_reassignment; exact source oracle, test-only.; Original named infrastructure assertion test_form_binding_identity_and_nested_shadow; exact source oracle, test-only.; Original named infrastructure assertion test_template_segments_nested_escapes_and_tag; exact source oracle, test-only.; Original named infrastructure assertion test_regex_division_and_comment_tokens; exact source oracle, test-only.; Original named infrastructure assertion test_object_members_spreads_duplicates_and_computed; exact source oracle, test-only.; Original named infrastructure assertion test_recovery_uses_proven_siblings_only; exact source oracle, test-only.; Original named infrastructure assertion test_unicode_byte_ranges_roundtrip; exact source oracle, test-only.; Original named infrastructure assertion test_one_js_tree_per_revision_across_consumers; exact source oracle, test-only.; Original named infrastructure assertion test_concurrent_parser_isolation_and_cache_bound; exact source oracle, test-only. |
| `python/tests/diagnostics/test_facts_json.py` | Original named infrastructure assertion test_nested_members_duplicate_keys_and_exact_ranges; exact source oracle, test-only.; Original named infrastructure assertion test_strict_json_rejects_comments_trailing_comma_nonfinite; exact source oracle, test-only.; Original named infrastructure assertion test_invalid_escape_and_eof; exact source oracle, test-only.; Original named infrastructure assertion test_bounded_depth_and_cancellation; exact source oracle, test-only.; Original named infrastructure assertion test_embedded_allowlist_rejects_arbitrary_string; exact source oracle, test-only.; Original named infrastructure assertion test_eval_field_and_property_setter_context; exact source oracle, test-only.; Original named infrastructure assertion test_client_script_record_and_unknown_owner; exact source oracle, test-only.; Original named infrastructure assertion test_fetch_from_is_reference_not_js; exact source oracle, test-only.; Original named infrastructure assertion test_embedded_escape_astral_and_synthetic_span_mapping; exact source oracle, test-only.; Original named infrastructure assertion test_invalid_surrogate_no_embedded_analysis; exact source oracle, test-only.; Original named infrastructure assertion test_distinct_units_share_selected_js_parser; exact source oracle, test-only. |
| `python/tests/diagnostics/test_facts_patches.py` | Original named infrastructure assertion test_order_duplicates_sections_and_comments; exact source oracle, test-only.; Original named infrastructure assertion test_entries_before_section_and_repeated_unknown_headers; exact source oracle, test-only.; Original named infrastructure assertion test_execute_opaque_not_run; exact source oracle, test-only.; Original named infrastructure assertion test_crlf_and_eof_ranges; exact source oracle, test-only.; Original named infrastructure assertion test_missing_vs_empty_vs_unknown; exact source oracle, test-only.; Original named infrastructure assertion test_live_overlay_and_dependency_capture; exact source oracle, test-only. |
| `python/tests/diagnostics/test_facts_hooks.py` | Original named infrastructure assertion test_static_assignment_and_nested_key_provenance; exact source oracle, test-only.; Original named infrastructure assertion test_opaque_hook_is_not_absent; exact source oracle, test-only.; Original named infrastructure assertion test_external_registration_uses_own_identity; exact source oracle, test-only.; Original named infrastructure assertion test_shared_cst_and_static_evaluator_once; exact source oracle, test-only.; Original named infrastructure assertion test_symbol_signature_and_negative_dependency; exact source oracle, test-only. |
| `python/tests/diagnostics/test_facts_translations.py` | Original named infrastructure assertion test_python_percent_format_fstring_concat; exact source oracle, test-only.; Original named infrastructure assertion test_assigned_value_shadow_and_branch_unknown; exact source oracle, test-only.; Original named infrastructure assertion test_js_templates_tagged_escapes_and_concat; exact source oracle, test-only.; Original named infrastructure assertion test_placeholders_escaped_and_named; exact source oracle, test-only.; Original named infrastructure assertion test_message_argument_spans_and_raw_binding; exact source oracle, test-only.; Original named infrastructure assertion test_embedded_translation_spans_map_to_json; exact source oracle, test-only.; Original named infrastructure assertion test_translation_provider_does_not_reparse; exact source oracle, test-only. |

### Additional scoped integration paths

| Path | Required change |
|---|---|
| `build/package_native.py` | Implement reusable current-cell development staging and manifest generation before native subprocess consumers; full all-target release matrix later. |
| `python/tests/test_server.py` | Native local staged LSP bootstrap smoke before broader transport integration. |
| `python/tests/test_mcp_server.py` | Standalone local staged stdio bootstrap smoke; no environment fallback. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/bench_graph.py | SCOPED SHARED | C05 | existing structured patch/index lookup integration only | Use for this task only |
| python/frappe_engine/dep_inspector.py | MODIFY | C07 | Update dependency import; expose only required static signature and symbol facts. | Use for this task only |
| python/frappe_engine/diagnostics/context.py | SCOPED SHARED | C08 | shared capture/fact port contracts only | Use for this task only |
| python/frappe_engine/diagnostics/facts/__init__.py | CREATE | C08 | Fact package marker. | Use for this task only |
| python/frappe_engine/diagnostics/facts/hooks.py | CREATE | C08 | Hook assignments, provenance and signature facts using shared services. | Use for this task only |
| python/frappe_engine/diagnostics/facts/javascript.py | CREATE | C08 | Diagnostic-specific JS facts over chosen shared analyzer; parser selection P04. | Use for this task only |
| python/frappe_engine/diagnostics/facts/json.py | CREATE | C08 | JSON structural and embedded-expression facts; exact supported fields P04/P16. | Use for this task only |
| python/frappe_engine/diagnostics/facts/patches.py | CREATE | C08 | Adapt shared structured patch entries to diagnostic context; no second patch parser. | Use for this task only |
| python/frappe_engine/diagnostics/facts/python.py | CREATE | C08 | Diagnostic-specific facts over shared PythonSource and analyzer; no independent parser. | Use for this task only |
| python/frappe_engine/diagnostics/facts/translations.py | CREATE | C08 | Cross-language translation, literal and formatting facts. | Use for this task only |
| python/frappe_engine/hook_index.py | MODIFY | C07 | Extend only hook dependency/index facts required by approved rules. | Use for this task only |
| python/frappe_engine/hooks_evaluator.py | MODIFY | C07 | Extend hook facts/provenance as required; preserve evaluation restrictions. | Use for this task only |
| python/frappe_engine/js_analyzer.py | MODIFY | C06 | Shared parser/facts extension, P04 selects technique; preserve non-diagnostic editor consumers. | Use for this task only |
| python/frappe_engine/models.py | SCOPED SHARED | C04 | shared prepared fact fields only | Use for this task only |
| python/frappe_engine/parso_analyzer.py | MODIFY | C06 | Extend shared analysis facts; remove rule-specific logic only once replacements preserve all required consumers. | Use for this task only |
| python/frappe_engine/patches.py | CREATE | C06 | Single shared structured patch parser; pure text parsing; no engine or diagnostics import. | Use for this task only |
| python/frappe_engine/python_source.py | MODIFY | C06 | Extend reusable source and bindings facts, not a new parser. | Use for this task only |
| python/frappe_engine/registry/__init__.py | MODIFY | C06 | Conditional exports only for approved metadata changes. | Use for this task only |
| python/frappe_engine/registry/constants.py | MODIFY | C06 | Conditional shared semantic constants as required; no rule registry. | Use for this task only |
| python/frappe_engine/registry/hooks.py | MODIFY | C06 | Conditional hook metadata necessary for validation; preserve existing version and editor behavior. | Use for this task only |
| python/frappe_engine/registry/js_apis.py | MODIFY | C06 | Conditional diagnostic-related API metadata; preserve completion and semantic behavior. | Use for this task only |
| python/frappe_engine/registry/py_client_perms.py | MODIFY | C06 | Conditional permission API metadata changes required by rules. | Use for this task only |
| python/frappe_engine/registry/py_core.py | MODIFY | C06 | Update rule hints such as n_plus_one_in_loop only as required; preserve API metadata. | Use for this task only |
| python/frappe_engine/registry/py_db.py | MODIFY | C06 | Update API metadata only for required diagnostic coverage; preserve completion metadata. | Use for this task only |
| python/frappe_engine/registry/py_doc.py | MODIFY | C06 | Conditional document API metadata changes required by rules. | Use for this task only |
| python/frappe_engine/registry/py_runtime_utils.py | MODIFY | C06 | Conditional runtime API metadata changes required by rules. | Use for this task only |
| python/frappe_engine/registry/resolver.py | MODIFY | C06 | Conditional version metadata adaptation; not a diagnostic rule registry. | Use for this task only |
| python/frappe_engine/registry/types.py | MODIFY | C06 | Conditional metadata contract change with all registry consumers reconciled. | Use for this task only |
| python/frappe_engine/registry/versions/__init__.py | MODIFY | C06 | Conditional version-specific metadata only if needed; no blanket elimination of existing framework version support. | Use for this task only |
| python/frappe_engine/registry/versions/_template.py | MODIFY | C06 | Conditional metadata template change only if API contracts change. | Use for this task only |
| python/frappe_engine/schema_index.py | MODIFY | C07 | Extend only relevant schema dependencies and invalidation facts. | Use for this task only |
| python/frappe_engine/schema_merger.py | MODIFY | C07 | Update dependency import; expose required effective-schema facts, preserve behavior. | Use for this task only |
| python/frappe_engine/semantic_tokens.py | MODIFY | C12 | Narrow shared neutral controller lookup consumer migration; preserve unrelated token behavior. | Use for this task only |
| python/frappe_engine/signature_help.py | MODIFY | C12 | Add shared symbolic binder only; preserve display signatures. | Use for this task only |
| python/frappe_engine/site_context.py | MODIFY | C05 | Extend only site and completeness facts if contracts require. | Use for this task only |
| python/lsp_common/native_bundle.py | CREATE | C03 | Shared native bootstrap | Use for this task only |
| python/tests/conftest.py | CREATE | VERIFY | Test import/bootstrap and shared pytest fixtures only; preserve existing unittest support. | Use for this task only |
| python/tests/diagnostics/conftest.py | CREATE | VERIFY | Thin shared diagnostic test builders | Use for this task only |
| python/tests/diagnostics/fixtures/README.md | CREATE | VERIFY | Fixture format and provenance; self-contained authored and upstream cases; P21 selects exact files. | Use for this task only |
| python/tests/diagnostics/fixtures/cases.json | CREATE | VERIFY | Exact acceptance case manifest | Use for this task only |
| python/tests/diagnostics/fixtures/runtime-contracts.json | CREATE | VERIFY | Runtime verification contract certificates | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/.github/workflows/ci.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `fc410c9524b4b87cc569394c00e1924976c20e725a9fcfbe9961a6a68c0ca1cc`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/LICENSE | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `abf723bf3ba8076007029ae128f8894aec378d23c2a59beae3f670d416a39dc9`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/Makefile | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `5384a3bc9c00948ac6eeaf1af4d8a30ccbffd05f9c9b85065b6dbd3ac55fbb44`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/code_quality.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `1f64166dae8ae97ef91ac981511dd2bd68e71167aee103ed06c0f9e22e641775`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/code_quality.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `50406a71656e54d3840b5757e5f8db435f3c576f71cc2eaa06a6c1d9b3de9e07`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/frappe_correctness.js | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `489f2cdd3e8855d3b087ef9869116f9b9f40f2ed7e2f36dd89f7c8548caf3fc5`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/frappe_correctness.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `1381b0b81ff8ee3bf45f96efbc366ef7d7e42158df6f7d39c0679df9ae6879a5`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/frappe_correctness.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `6537ce6fae62a3ab8719e8ba4828701c468425b513053ddace6073cbeebc2231`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/hooks.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `3d535f0447ed91c73846e601e8fbe791aac42f472cc3862cc106febee4b9e5a4`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/hooks.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `e3cd2cab1c7585b963a024d00118bcd6e9ae6d565ba7937e2d483ee8c06c7995`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/report.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `1a8051a8b7664f7abd3ed7df4f90d92f7c8bfe48fdfdbc1d7bcb47e96b5f834f`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/report.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `9603dd9b751d3db14999f0a8516c0bdcbf5faf45622d674a891ab2197859ece5`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/authorization.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `b7c1acaa87ee259d572fea5dc3843aa30f5e79278ef26bc05159042fdfe4eee2`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/filesystem.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `21b0e501b6710731917d09148234f41ce82d8d02379d357b77c457f27177e05e`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/format_string_injection.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `c424d4f3d0a42d52e7defb1586ea0a829bbebbdfb66dc84b3cfb472d6a1a8451`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/format_string_injection.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `8c293287700304086f4cca45eb2a7b1a78368107bfce061762ed0770f24056d7`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/rce.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `9115fc011565cb6486b7d2503f9c1b6efc648f979981124f5e5d0c644780bc1b`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/rce.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `ef3613a991be46cafde7e9caf8a418a94ddc17763bcb434945d31c6b6b0c671a`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/sql.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `219f3436665cfb2cf57df4bf783c137afcfa86e13a98b693b0814edf73c34d7c`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/whitelisted.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `92205341d2fed4269830bca58317e2682a0ccaeee07b3eb50d2c98c14f964919`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/security/whitelisted.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `64a1b4f2b34eb927d1bd9f71298d30497af88f47580306d533a32621fab5cd21`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/translate.js | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `7d8bc9486abbbd006b46c5f34fbb0e95aa6fd1b04a459b478cfe08f08cc5643b`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/translate.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `8a42ff0bd7c11e871ccc1703b1404e57e1c7990e93f6ff705009c438a12271ee`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/translate.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `ea8560f305810f69c0c6bdfc2e079f565f0a7b2d0bf9fc3904c2eb246af2ce99`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/ux.js | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `7893dd2133a2f9e18a3ee87fabf95dc6649770354ad760cc453c16a9d13c47be`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/ux.py | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `f95e8c80fcf082210ec3db496609099e2aac48cccc9c2ca0b78769c360377518`. | Use for this task only |
| python/tests/diagnostics/fixtures/upstream/rules/ux.yml | CREATE | VERIFY | Exact test-only original bytes; SHA-256 `b8f42126483ec70341a8928b9768440e43dd9061a15d923ef4fb667f7fd62e3a`. | Use for this task only |
| python/tests/diagnostics/test_facts_hooks.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_facts_javascript.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_facts_json.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_facts_patches.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_facts_python.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_facts_translations.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/verify_traceability.py | CREATE | VERIFY | Test-only traceability verifier | Use for this task only |
| python/tests/test_bench_engine.py | SCOPED SHARED | VERIFY | structured patch parsing consumer regression only | Use for this task only |
| python/tests/test_registry_python_tree_and_hooks.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Use for this task only |
| python/tests/test_semantic_tokens.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Use for this task only |
| python/tests/test_static_analysis.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Use for this task only |
| python/tests/test_versioned_registry.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Use for this task only |
| python/frappe_engine/index.py | CRC scoped overlay | C05 | Shared bucket/view projection integration; no duplicate index | Use for this task only |
| python/frappe_engine/bench_graph.py | CRC scoped overlay | C05 | Prepare compact contribution producers and consumer adapters, not durable migration | Use for this task only |
| python/frappe_engine/schema_index.py | CRC scoped overlay | C07 | Share immutable records; preserve effective metadata and reverse edges | Use for this task only |
| python/frappe_engine/schema_merger.py | CRC scoped overlay | C07 | Guarded fixture/custom projections; shared effective views; parity | Use for this task only |
| python/frappe_engine/hook_index.py | CRC scoped overlay | C07 | Structured ordered hook contributions and provenance | Use for this task only |
| python/frappe_engine/hooks_evaluator.py | CRC scoped overlay | C07 | Capture locators from actual source; guarded projection | Use for this task only |
| python/frappe_engine/dep_inspector.py | CRC scoped overlay | C07 | Canonical symbols and lazy exact RHS/literal resolution | Use for this task only |
| python/frappe_engine/python_source.py | CRC scoped overlay | C06 | Bounded shared prepared-source lifetime; no oversize cold entries | Use for this task only |
| python/frappe_engine/parso_analyzer.py | CRC scoped overlay | C06 | Canonical symbols, compact call and binding facts | Use for this task only |
| python/frappe_engine/js_analyzer.py | CRC scoped overlay | C06 | Compact call-reference projection and bounded prepared source | Use for this task only |
| python/frappe_engine/patches.py | CRC scoped overlay | C06 | Approved ordered grammar; no raw text in index | Use for this task only |
| python/mcp_protocol.py | CRC scoped overlay | C14 | Reference query and symbol consumer migration; remove independent full-analysis caches at coherent cutover; no diagnostic tool switch | Use for this task only |
| python/tests/test_mcp_server.py | CRC scoped overlay | VERIFY | CR-C-T03/T08/T09 consumer parity; preserve existing tests | Use for this task only |
| python/tests/test_bench_engine.py | CRC scoped overlay | VERIFY | CR-C-T01/T04/T05 projection equivalence | Use for this task only |


### Acceptance tests

Execute tests assigned to `WP-02` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->

# Plan 08 — Editor Intelligence, Semantic Tokens, Static SQL (`F068`), Jinja, Native Snippets & Scaffolds

**Prerequisite:** Plan 07 Shared Host Core (`S01`–`S03`) · **Parallel with:** Plan 07 Bench tasks & Plan 09 · **Components:** `C06`, `C07`, `C12`, `C13`, `C19`, `C25`, `C26`, `C28` · **SLAs:** `SLA-2`, `SLA-3`, `SLA-6` · **Features:** `F005`, `F018`–`F034`, `F036`, `F038`–`F044`, `F068`, `F071`–`F073`, `F076`, `F079`, `F081`, `F082`
**References (read before coding):** [Editor intelligence contracts](../../developer-docs/editor-intelligence.md) · [Jinja template contracts](../../developer-docs/templates.md) · [Snippets & scaffolding contracts](../../developer-docs/snippets-and-scaffolding.md) · [Versioned API registry (`F021`)](../../developer-docs/registry.md)
**Reconstructed UI wireframes & preview layouts (DRY — retained in legacy Plans 08–09):** [Rename-impact preview (`F076`)](../../plans/plans/08-editor-and-scaffolds.md#ui-layout-and-interaction-implementation--read-only-rename-impact-preview) · [Translation catalogue (`F079`)](../../plans/plans/08-editor-and-scaffolds.md#ui-layout-and-interaction-implementation--translation-catalogue-projection) · [Static SQL preview (`F068`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--static-sql-preview)

Deliver fast, SQLite-backed editor intelligence, semantic highlighting, static SQL preview (relocated cleanly from Live-Site Workbench), Jinja templates, native VS Code snippets (consolidated into 1 declarative task), and multi-file scaffolds using native `WorkspaceEdit` preview.

---

## Task 08.1 — DocType, Field, `eval:`/JSON & Method Autocomplete (`F018`, `F019`, `F020`, `F021`)

**Files:** `python/frappe_vscode/editor_service.py`, `python/frappe_vscode/handlers/*`, `python/tests/test_editor_completions.py`

**Behavior:**
- **`F018` DocType Autocomplete:** Qualified Python/JS API & form slots only (ignore unrelated quoted strings); Single vs regular filtering; caps: 10 ordinary / 20 Single DocTypes with `isIncomplete` flag; quote-safe replacement ranges.
- **`F019` Field Autocomplete:** Owner-aware parent vs child table fields (`frappe.ui.form.on`, child handlers, `doc.*`, `Dynamic Link` same-scope selector, `add_fetch`), excluding layout fields in value roles; cap: 30 fields with `isIncomplete` flag.
- **`F020` `eval:` Expression & JSON IntelliSense:** DocType JSON `fetch_from` (resolving proven `Link` chains), `eval:` JS expressions, and encoded link-filter JSON using reversible decoded-to-raw `SourceMap` spans (preserving escapes/quotes; refusing malformed escapes).
- **`F021` Supported Methods Completion (Unblocked):** Driven directly by `VersionedRegistry` (`C06` from Plan 02) for version-qualified Python, `doc.*`, and JS API methods & keyword arguments.

**TDD Cycle:** Red → Green → Refactor in `python/tests/test_editor_completions.py`.

---

## Task 08.2 — Semantic Highlighting (`F081`) & Hover / Signature Help / Inlay Hints / Outline (`F082`)

**Files:** `python/frappe_engine/{semantic_tokens,signature_help}.py`, `python/frappe_vscode/editor_service.py`, `typescript/src/semantic/{semanticTokensProvider,semanticTokensCore}.ts`, `python/tests/{test_semantic_tokens,test_hover_signature_inlays}.py`, `typescript/test/semanticTokensProvider.test.ts`

**SRP Separation:**
- **`F081` Semantic Highlighting:** Layer verified Frappe semantic tokens (`frappeDocType`, `frappeField`, `frappeEndpoint`, `frappeHook` + modifiers `frappeCustom`, `frappeWhitelisted`, `frappeGuest`) safely over Pylance/JS tokens respecting `frappe-vscode.semanticHighlighting.{enabled,mode}` (`auto` | `frappeOnly` | `off`), backed by `C07` SQLite + overlays.
- **`F082` Hover, Signature Help, Inlay Hints & Outline:**
  - **Hover:** DocType/field schema & base/effective provenance, API/hook signature & deprecation notices, endpoint metadata (never inferring live permissions).
  - **Signature Help:** Active parsed argument/keyword tracking with nested-call isolation via `VersionedRegistry`.
  - **Inlay Hints:** Configurable inferred DocType/field hints for bound document variables.
  - **Document Outline:** Structured symbols for DocType JSON sections/fields and `patches.txt` phase headers/entries.

**TDD Cycle:** Red → Green → Refactor in Python and TS unit suites.

---

## Task 08.3 — Hooks, Patches & Endpoint Navigation + Bidirectional References (`F034`, `F036`, `F038`, `F039`, `F040`, `F041`)

**Files:** `python/frappe_vscode/navigation_service.py`, `python/tests/test_editor_navigation.py`

**Behavior:**
- **`F034` & `F039` (`hooks.py`):** Dotted-path completion (cap 40, kind-filtered: module/callable/class) and bidirectional navigation between hook registrations (`doc_events`, `override_whitelisted_methods`, `override_doctype_class`, `extend_doctype_class`, assets) and their targets.
- **`F036` & `F038` (`patches.txt`):** Phase header (`[pre_model_sync]`/`[post_model_sync]`) & module completion, and navigation from registration entry → top-level `execute()` definition (preserving suffix keys & legacy files without auto-converting).
- **`F040` Whitelisted Methods in JS:** Navigate `frappe.call` / `frappe.xcall` / `frm.call` targets to original and override Python definitions (distinguishing source definition from HTTP eligibility).
- **`F041` DocType & Field References:** Go to Definition, Find All References, and Peek across Python, JS, JSON, hooks, patches, reports, and templates via `C05` `references_and_relations`, clearly separating proven vs uncertain candidates and incomplete coverage.

**TDD Cycle:** Red → Green → Refactor in `python/tests/test_editor_navigation.py`.

---

## Task 08.4 — Static SQL Preview (`F068`), Rename-Impact Preview (`F076`) & Translation Catalogue (`F079`)

**Files:** `python/frappe_engine/{sql_preview,source_catalogs}.py`, `python/frappe_vscode/rename_impact.py`, `typescript/src/features/registerEditorFeature.ts`, `python/tests/{test_sql_preview,test_rename_impact,test_translations_catalog}.py`

**SoC & PoLA Fixes:**
- **`F068` Static `frappe.get_all` / `frappe.qb` SQL Preview (relocated from Live-Site Workbench):** Pure static compilation (`C12`/`C07`, zero `C15` live-site dependency, zero code/SQL execution) for qualified literal `frappe.get_all` and `frappe.qb` expressions, outputting dialect-quoted SQL + separate redacted bound parameters. Returns explicit `unsupported` for dynamic expressions rather than guessing.
- **`F076` Safe Source Rename-Impact Preview:** Command explicitly titled **`Frappe: Preview Rename Impact`** (distinct from mutating `F2` Rename Symbol). Partitions proven usages (owner-scoped so `Order.status` never mixes with `Item.status`), uncertain dynamic candidates, generated `.d.ts` files, and migration notes in a read-only preview.
- **`F079` Source Translation Catalogue Tooling (`C26`):** Parse quoted 2/3-column app translation CSVs preserving provenance/context/duplicates, map source `_()`/`__()` keys to CSV cells, validate placeholder identity/multiplicity on diffs, and open verified locations without silent overwrites.

**TDD Cycle:** Red → Green → Refactor across all three unit suites.

---

## Task 08.5 — Static Jinja & Embedded Templates (`F042`, `F043`, `F044`)

**Files:** `python/frappe_engine/template_context.py`, `python/tests/test_template_context.py`

**Behavior:**
- **`F042` Frappe Context Suggestions:** Static context resolution for Print Formats and Web Views with proven DocType binding (never guessing from filename or executing templates); version-qualified Jinja helpers (`frappe.format`, `frappe.db.get_value`, `frappe.get_doc`, `frappe.utils.*`, `frappe.render_template`) and `hooks.py` `jinja` methods/filters.
- **`F043` Document Field Suggestions:** `doc.<field>` and `doc.get_formatted("...")` completion & hover with custom-field provenance, respecting variable aliasing/shadowing.
- **`F044` Child Table & Nested Loop Awareness:** Track `{% for row in doc.items %}` and nested `{% for tax in row.taxes %}` row owners with proper inner shadowing, outer restoration, and no leakage into `{% else %}` or post-loop scopes. Static `include`/`extends`/`macro` context propagation where authorized.

**TDD Cycle:** Red → Green → Refactor in `python/tests/test_template_context.py`.

---

## Task 08.6 — Native VS Code Snippets (`F022`–`F033` Consolidated)

**Files:** `snippets/frappe-python.json`, `snippets/frappe-javascript.json`, `package.json`, `typescript/test/snippets.test.ts`

**KISS / PoLA Redesign (1 cohesive task replacing 12 sequential tasks):**
- Contribute standard declarative VS Code snippets via `package.json` `contributes.snippets` with clear prefixes and native tab stops:
  - **JavaScript (`frappe-javascript.json`):** `F022` `frappe.ui.form.on`, `F023` `frappe.call` / `frappe.xcall` / `frm.call` (callback & async), `F024` `frappe.db.get_value` / `frappe.db.get_list`, `F025` `frm.add_custom_button` (with `__()`).
  - **Python (`frappe-python.json`):** `F026` `@frappe.whitelist()` (auth default + explicit `allow_guest=True`), `F027` `frappe.get_list` / `frappe.get_all` / `frappe.qb.get_query`, `F028` `frappe.db.get_value` / `set_value` / `set_single_value`, `F029` `frappe.get_doc` / `frappe.new_doc`, `F030` `doc_events`, `F031` `scheduler_events` (frequencies & `cron`), `F032` `override_whitelisted_methods` / `override_doctype_class` / `extend_doctype_class` (v16+), `F033` `fixtures`.

**TDD Cycle:**
1. **Red:** Write `typescript/test/snippets.test.ts` validating JSON syntax, unique prefixes, valid tab-stop order, version-safe defaults (e.g., auth whitelist default, permission-filtered `get_list` default, `__()` wrapped buttons), and 12/12 `F022`–`F033` coverage.
2. **Green:** Author both snippet JSON files and register in `package.json`.
3. **Refactor:** Verify `docs/snippets-and-scaffolding.md` documents exact prefixes and examples.

---

## Task 08.7 — Multi-File Scaffolds (`F005`, `F071`, `F072`, `F073` & Fixtures Generator)

**Files:** `python/frappe_engine/scaffold_plans.py`, `typescript/src/commands/{scaffold_commands,scaffold_core}.ts`, `python/tests/test_scaffold_plans.py`, `typescript/test/host/editor.test.ts`

**KISS / PoLA Redesign:**
- Pure Python planner (`scaffold_plans.py`, `C28`) returns deterministic `WorkspaceEdit` plans (with `ChangeAnnotation.needsConfirmation = true` so VS Code displays a native preview before writing) via a single read-only LSP route `frappe/scaffolds/prepare`:
  - **`F005` Patch Creation (`frappe-vscode.newPatch`):** Sanitize name, create missing package/module stub with idempotent `execute()`, and append to chosen `[pre_model_sync]`/`[post_model_sync]` section in `patches.txt` (preserving comments/existing entries; rejecting duplicates/conflicts).
  - **`F071` Whitelisted API Pair (`frappe-vscode.newWhitelistedApi`):** Authenticated Python endpoint stub + matching JSDoc-typed JS `frappe.call`/`frappe.xcall` snippet copied to clipboard or inserted via preview.
  - **`F072` Scheduler Job Helper (`frappe-vscode.newScheduledJob`):** Handler stub + additive `scheduler_events` registration in `hooks.py` (preserving existing entries & comments).
  - **`F073` TypeScript Interface Generator (`frappe-vscode.generateTypeScriptInterface`):** Deterministic `.d.ts` partial document interface from effective DocType schema (nullable/optional properties, child-table row interfaces, `Select` string unions, `unknown` for unresolved types; never blindly overwrites conflicting files).
  - **`frappe-vscode.generateFixturesSnippet`:** Indexed DocType & filter snippet generator for `hooks.py`.

**TDD Cycle:** Red → Green → Refactor in `test_scaffold_plans.py` + `typescript/test/host/editor.test.ts` + interactive latency perf smoke (`SLA-2`: warm completion/hover p95 ≤ 150 ms).

---

## Plan 08 Exit Gate

- All editor features (`F005`, `F018`–`F034`, `F036`, `F038`–`F044`, `F068`, `F071`–`F073`, `F076`, `F079`, `F081`, `F082`) pass Tier 1 unit tests and Tier 2 `host/editor.test.ts`.
- Interactive editor latency smoke benchmark passes (`SLA-2`).
- `docs/editor-intelligence.md`, `docs/snippets-and-scaffolding.md`, `docs/templates.md`, and their `developer-docs/` counterparts match 100%.

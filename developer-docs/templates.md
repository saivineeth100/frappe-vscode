# Jinja completion and template analysis

The template context service owns static context resolution, with shared source analysis, semantic lookups and editor adapters.

Template IntelliSense uses the existing language client and LSP completion route for supported HTML/Jinja file contexts, with the same source capture and UTF-16 mapping. It does not create a second language server or enable Python/JavaScript diagnostics for template files. Unknown roles, stale captures, ordinary HTML and unsupported template constructs do not produce guessed Frappe suggestions.

[Developer home](README.md) · [User guide](../docs/templates.md)

The template context service derives static Jinja lexical bindings and maps source coordinates. Shared parsing, registry and effective schema services provide the facts; the editor service projects completion and navigation results. No template rendering, application imports, live data acquisition or independent index is required.

**Find a topic**

- [Qualified Jinja context, globals, filters and embedded-role routing](#qualified-jinja-context-globals-filters-and-embedded-role-routing)
- [Known document schema context and field-name insertion](#known-document-schema-context-and-field-name-insertion)
- [Lexical row binding for child-table and nested loops](#lexical-row-binding-for-child-table-and-nested-loops)

```mermaid
flowchart TD
    Source[Authorized template or proven embedded role] --> Parse[Tolerant static syntax and lexical facts]
    Parse --> Role{Qualified language and token role}
    Role -->|Text / comment / raw| None[No expression candidates]
    Role -->|Proven embedded JS or condition| JS[`eval:` Expression IntelliSense shared parser and map]
    Role -->|Jinja expression or statement| Lex[Template context service lexical scope and context]
    Lex --> Registry[Shared source analysis/Semantic lookup service qualified exports and hook facts]
    Lex --> Schema[Shared source analysis/Semantic lookup service effective document schema]
    Lex --> Include[Static authorized context transfer]
    Registry --> Candidates[Proven candidates with provenance]
    Schema --> Candidates
    Include --> Candidates
    JS --> Map[Reversible raw boundary map]
    Candidates --> Map
    Map --> Gate{Current authorized exact range?}
    Gate -->|Yes| Native[Native UTF-16 completion / DocType References navigation]
    Gate -->|No| Unknown[Withhold unproven range or stale result]
```

```mermaid
flowchart TD
    Root[Root: doc = Alpha Order] --> Iterable[Resolve doc.items in outer scope]
    Iterable --> Row[Body: row = Alpha Line]
    Row --> InnerIterable[Resolve row.taxes before inner binding]
    InnerIterable --> Inner[Inner body: tax = Alpha Tax]
    Inner --> EndInner[End inner loop: restore outer scope]
    EndInner --> RowAgain[Outer row remains Alpha Line]
    RowAgain --> EndOuter[End outer loop: no assumed row value]
    Iterable --> Else[Else: no assumed row value]
    InnerIterable -->|Unproven table relationship| Unknown[Unknown element binding]
```

```mermaid
sequenceDiagram
    participant E as Native editor
    participant T as Template context service context resolver
    participant F as Shared schema / registry facts
    participant M as Source map
    E->>T: Captured source, position and context
    T->>F: Proven document / export / lexical dependency request
    F-->>T: Exact facts or incomplete / unknown observation
    T->>M: Compose decoded boundaries to raw source and UTF-16
    alt Valid current generation
        T-->>E: Bounded proven candidates and provenance
    else Unknown role, stale, canceled or unmappable
        T-->>E: Withhold unsupported projection
    end
    Note over E,F: No rendering, import, live record query or arbitrary execution
```

## Context resolution and completion behavior

### Qualified Jinja context, globals, filters and embedded-role routing

Offer context names and version-qualified registered Jinja exports, not the Python API surface or an unrestricted method list. Examples frappe.format, frappe.db.get_value, frappe.get_doc, frappe.utils.*, frappe.render_template are candidates only where the actual Jinja safe namespace exposes them for the selected version/context; no guessing callable members from Python existence.

Use shared static registry/HookSpec facts and qualified Jinja methods/filters declarations (literal supported forms); resolve exact names, roles and source targets via index without loading modules or evaluating hook expressions. Unknown export, version, opaque hook, unresolved binding or ambiguous effective registration stays unknown; show individual proven contributions with app provenance, effective winner only from qualified order.

Distinguish method/namespace and filter pipe contexts from general local names, filter args and unrelated text; expose static signature/description only where proven; no wildcard expansion of unqualified namespace. Inheritance/include/import/macro contexts require a statically proven authorized target, verified language semantics and actual context transfer; respect with/without context, lexical shadowing and block boundaries, no invented inherited `doc`, no loading outside approved root or transitive unrestricted scanning. Cyclic/missing/dynamic templates become incomplete/unknown.

Embedded JS/condition roles route to `eval:` Expression IntelliSense and existing parser for proven properties, with reversible maps; malformed escapes or unsafe dynamic expressions cannot yield false ranges or completion.

No new diagnostic, custom script editor, rendering or live source lookup. Proven methods/filters and template paths may navigate through DocType References, not generic string matching.

### Known document schema context and field-name insertion

Resolve Print Format .html and Web View contexts from actual proven linked DocType metadata or explicit static context evidence, not file name, arbitrary `doc`, or live record contents. Retain provenance and distinguish base from effective custom metadata per shared Field Autocomplete/schema contract; unknown/ambiguous linked DocType withholds field candidates, partial schema can expose known fields with incompleteness.

Bind lexical variables to proven document facts only; shadowed local scalar, null/unknown value, dynamic selector or macro argument without evidence cannot inherit the root schema. A nullable field on a proven document still has a schema identity; this is not runtime presence or non-null certification.

For `doc.<fieldname>` offer exact value-role fields including eligible table fields and qualified standard fields; do not present layout/non-value field as value, guess link dereference, or treat field labels as identifiers. For `doc.get_formatted("field")` recognize exact qualified method and argument role and use proven field names, preserve quote form and replace literal content only.

Do not suggest fields inside arbitrary string or unproven receiver/method. Proven `set` alias or context transfer carries owner only with lexical/assignment evidence; unknown/reassigned/shadowed alias drops inference.

Use DocType References exact schema source spans for definition/reference/Peek; inherited or custom field provenance shown, no live DB/site calls or independent schema cache.

### Lexical row binding for child-table and nested loops

Recognize `for row in doc.items` only where captured expression resolves a qualified table role and exact child DocType; no inference from loop variable name or observed sample list.

Use shared effective metadata for Table and Table MultiSelect only when the child-row relationship and grammar are qualified. Root and child owners stay distinct; row field names, formatted argument and navigation reuse Document Field Suggestions rather than a second field provider. Nested table loops bind each new name from the iterable's outer scope before body scope is introduced; same-name inner variable shadows only in its body, restores outer binding after endfor.

Empty runtime table does not invalidate statically known row schema inside body, but no row value is assumed in else or after the loop; loop helper context is qualified independently, not child schema. A literal filtered iteration retains owner only if static transformation is proven to preserve element shape; unresolved filters, arbitrary calls, dynamic iterable, unknown parent, missing child metadata, non-table or unsupported unpacking produce unknown instead of guessing.

Scope restoration, loop-local assignments, inherited blocks, macro parameters and includes follow qualified grammar, not Python lexical assumptions. Tolerant incomplete loops permit only proven prefix/body scope and exact token spans, unknown elsewhere; no execution, traversal of live rows or arbitrary depth scan without existing cancellation and resource bounds. Nested row and field references contribute only proven identities to DocType References, including same field spelling in multiple owners.

## Shared source query boundary

Use the same authorized SQLite semantic query ports and captured active-source overlays as other consumers. Do not construct a full workspace index or a per-feature database; preserve existing exact roles, ordering, spans, completeness, permissions and feature-specific limits. Query and UI results are request-local or bounded to actual active ownership. See [source index](source-index.md#sqlite-backed-semantic-index-and-query-lifecycle).

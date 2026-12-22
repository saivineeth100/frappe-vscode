# Editor intelligence and source navigation

[Documentation home](index.md) · [Snippets and scaffolding](snippets-and-scaffolding.md) · [Templates](templates.md) · [Developer reference](../developer-docs/editor-intelligence.md)

## Use editor suggestions and navigation

Open a Python controller, JavaScript form script, hook file or other supported source in your workspace. As you type, use the normal VS Code completion list, hover, signature help, inlay hints, Outline and Go to Definition / Find All References.

These features understand Frappe roles and the relevant app, DocType and field owner, including active unsaved changes where supported.

They inspect source rather than running it, importing modules or reading live records. If a result is incomplete or ambiguous, a missing suggestion does not prove that the item does not exist.

### Complete DocType and field names

Type a DocType or field name in a supported Frappe API argument or form context and invoke completion. For example, a recognized `frappe.ui.form.on("Alpha Order", ...)` declaration supplies the parent context; a proven child handler supplies the row context. For the illustrative schema, `Alpha Order.status` is a Select and `Alpha Item.status` is Data.

They are separate fields. `parent_only` is not a row field and `child_only` is not a parent field. `layout` is a Section Break, not a value candidate. An unrelated string such as `const label = "Alpha Order";` does not become a DocType argument by spelling alone.

Each completion request returns up to 10 ordinary DocTypes, 20 Single DocTypes or 30 fields, depending on the request. Incomplete indexing and limited result sets retain the incomplete indication. In a verified argument slot, completion replaces only the intended literal or token; it does not double existing quotes.

Hover can show type, label, options, required and effective/base provenance. Inlay hints are configurable inferred information, not runtime values. Dynamic Link follows a proven same-scope selector only. Unknown selectors, forwarded controllers or parent/row bindings remain unknown. Child-table query and `add_fetch` suggestions depend on the exact versioned argument roles and Link ownership.

A field name is not a permission grant.

### Embedded expressions and JSON

In DocType JSON, use completion inside a supported field or property expression, dependency or fetch path. `customer.code` is an example of a `fetch_from` path: resolve `customer` as a proven Link before offering fields of `Alpha Customer`.

Do not infer fields of an arbitrary object or another linked DocType. `eval:` JavaScript and encoded link-filter JSON use qualified grammar and reversible source maps. The editor preserves unrelated escaping and surrounding text. Malformed escape sequences, unpaired surrogates or ambiguous recovered spans cannot authorize insertion. An ordinary JSON string is not a script.

These features do not run expressions or extend the diagnostic scope.

### Dotted paths, hooks and patches

In `hooks.py`, start typing a registered dotted path and invoke completion. The list offers up to 40 matching package/module names or callable/class targets appropriate to that hook. A resolved definition may show signature, kind, docstring and app. Aliases and re-exports require proven lexical/index evidence.

A guessed runtime import, arbitrary quoted string or unresolved dynamic hook is not a target.

For example, these hook declarations register handler paths:

```python
doc_events = {"Alpha Order": {"validate": "alpha.handlers.validate_order"}, "*": {"on_update": ["alpha.handlers.audit"]}}
override_whitelisted_methods = {"alpha.api.submit_order": "beta.api.submit_order"}
override_doctype_class = {"Alpha Order": "alpha.controllers.CustomOrder"}
```

Navigate from the registration to its proven definition, or find the registrations of a definition. The original and replacement endpoint contributions remain distinct, and effective hook order is displayed only where qualified. Use the Inspector for execution-chain review. No hook is called by navigating to it.

In the authorized app `patches.txt`, header completion and outline follow the shared patch grammar. Select the relevant phase and proven module; do not convert an existing legacy file simply to obtain suggestions. For example, a patch file can contain both phase headers:

```text
[pre_model_sync]
alpha.patches.v1.old # keep
alpha.patches.v1.add_status

[post_model_sync]
alpha.patches.v1.other
```

Open a proven module-level `execute` binding from its registration. Multiple suffix keys may point to the same implementation but remain distinct registrations. An inline expression is not automatically a module `execute()` target. Phase and registration preview is static; actual migration and history remain explicit Bench workflows. See [patch scaffolding](snippets-and-scaffolding.md) for creating a patch.

### Endpoint navigation and signature help

From a recognized `frappe.call` or `frappe.xcall` target, inspect the source definition and where proven the original/override definitions and signature. In a qualified controller context, `frm.call` uses its controller contract rather than a global dotted endpoint. Whitelist, guest access, supported verbs and runtime permissions are separate observations.

A known source method may still be ineligible for HTTP execution. Signature help follows the active parsed argument/keyword; nested calls do not inherit the outer active argument. Unknown forwarding or args binding is not guessed. Source navigation does not invoke an endpoint. The authorized HTTP workbench owns explicit requests.

### Definitions, references and Peek

Place your cursor on a recognized DocType, field, hook, patch or endpoint reference and use Go to Definition, Find All References or Peek. DocType declarations, fields, controllers, hook/patch/endpoint registrations and proven template references have distinct target kinds. Source locations refer to the actual revision and raw range (including escaped/embedded content).

A same-named field on a different owner is not a reference. Uncertain candidates are separated from proven references, and incomplete coverage is explicit. Related report filter/backend links and generated types delegate to their owning features.

### Rename-impact preview

Choose the exact DocType or field identity and proposed name; inspect known usages, uncertain dynamic candidates, generated artifacts and migration consequences. The preview is read-only, not a workspace rename or schema migration.

For example, changing `Alpha Order.status` does not implicitly rename `Alpha Item.status`. Stale or unauthorized source invalidates the preview. Actual edits and native Desk schema administration require their own authorized workflows.

### Source translation catalogue

Review source key/context, language, app and source CSV cell. Quoted two- or three-column records, duplicate keys, context differences and inheritance require qualified interpretation. Missing/stale entries are asserted only for complete qualified extraction and relevant catalogue coverage. Compare proposed text and preserve placeholder identity/multiplicity; legal reorder requires proven format semantics. Separate translated calls remain separate.

Raw labels are not translated labels. No silent overwrite, runtime translation mutation or invented plural support. Open the verified source or explicitly review a qualified guarded edit.

### CodeLens and execution chain

Source facts can supply native lenses lazily. The lens may offer source navigation or a guarded operation only in a recognized role. Displaying a lens or opening its definition never executes anything; execution requires the qualified target and captured site to be explicitly authorized.

See [Bench and sites](bench-and-sites.md) and [Explorer and Inspector](explorer-and-doctype-inspector.md) for the owning contracts.

## Troubleshooting

| Observation | Response |
|---|---|
| Missing or ambiguous candidate | Check authorized app/root, active version, proven role and indexing coverage. Do not choose a guessed winner. |
| Field belongs to another DocType | Check parent/child or linked-owner context rather than matching spelling. |
| Stale result after editing or switching context | Request a fresh result against the captured current source. |
| Embedded source has invalid escaping | Repair the source explicitly; no uncertain-range insertion. |
| Signature or export is unknown | Review qualified registry and source; no import, execution or live query fallback. |

Method suggestions are limited to version-specific registry entries.

# Jinja and embedded templates

[Documentation home](index.md) · [Editor intelligence](editor-intelligence.md) · [Developer template contracts](../developer-docs/templates.md)

**In this guide**

- [Select a proven template context](#select-a-proven-template-context)
- [Document fields](#document-fields)
- [Child rows and nested loops](#child-rows-and-nested-loops)
- [Includes, inheritance and macros](#includes-inheritance-and-macros)
- [Embedded roles and source mapping](#embedded-roles-and-source-mapping)


## Select a proven template context

Open a Jinja template and use the VS Code completion list inside an expression, statement or filter. A Print Format or Web View must have a proven DocType/context binding before document-specific suggestions appear. File name, an arbitrary variable called `doc`, and a live sample record do not prove this.

Text, comments and raw blocks are not expression contexts. A partially typed expression receives only suggestions supported by the recovered syntax and exact source span.

The requested helper families include `frappe.format`, `frappe.db.get_value`, `frappe.get_doc`, `frappe.utils.*` and `frappe.render_template`. These are not a guaranteed Jinja namespace. The actual safe export for the selected version and context must be qualified. Registered Jinja methods and filters use the static hook registration and indexed source, not arbitrary Python imports or execution.

For example, an app can register Jinja methods and filters in `hooks.py`:

```python
jinja = {"methods": ["alpha.templating.custom_label"], "filters": ["alpha.templating.money_label"]}
```

In the fixture `custom_label` is a method and `money_label` a filter. A filter role is distinct from a general namespace/member role. Competing app registrations stay distinct unless effective order is proven. Static signature/description and navigation are available only from proven source. No template rendering, callable invocation or live record acquisition is performed for suggestions.

## Document fields

Suppose your template is linked to an `Alpha Order` DocType: `title`, nullable `notes`, table `items`, table multiselect `choices` and Link `party` have distinct schema roles. `section` is layout. The effective `custom_note` can appear with its custom-field provenance when known.

Use field-name completion on `doc.` or in the proven `doc.get_formatted("field")` argument. Only the field literal is replaced; the quote form remains unchanged. For example:

<!-- {% raw %} -->
```jinja
{{ doc.title }}
{{ doc.get_formatted("title") }}
```
<!-- {% endraw %} -->

A nullable field retains schema identity without guaranteeing a present or non-null runtime value. A Link identifier does not imply a dereferenced document. Proven assignment aliases may retain document binding, but shadowing or unknown reassignment removes inference. Unknown or ambiguous DocType binding withholds field candidates; partial schema may show only known candidates with incompleteness.

## Child rows and nested loops

The fixture establishes `Alpha Order.items` as Table of `Alpha Line`, and `Alpha Line.taxes` as Table of `Alpha Tax`. In this illustrative template, each loop body has a distinct row owner:

<!-- {% raw %} -->
```jinja
{% for row in doc.items %}
    {{ row.title }} {{ row.qty }}
    {% for tax in row.taxes %}
        {{ tax.rate }}
    {% endfor %}
    {{ row.get_formatted("qty") }}
{% endfor %}
```
<!-- {% endraw %} -->

The nested iterable resolves in its outer scope before the new row variable is introduced. An inner loop with the same variable name shadows it only in the inner body; the outer binding is restored afterward according to qualified grammar.

Do not infer a row value in an else block or after a loop. An empty runtime table does not erase statically proven row schema. A Table MultiSelect relationship must be qualified, and arbitrary filtered/called/dynamic iterables do not imply a row schema.

Only proven element-shape-preserving transformations retain the binding. Same field spelling on different row owners remains separate for navigation.

## Includes, inheritance and macros

A statically proven authorized template path may navigate to the indexed source. Context propagation must follow qualified include/import/inheritance/block/macro semantics, including with/without context. A macro parameter does not inherit the root DocType by name. Dynamic, missing, cyclic or unauthorized template targets remain incomplete or unknown.

No transitive arbitrary filesystem scanning. For example, an included `part.html` can suggest `doc.title` only when the parent context is known to carry into it.

## Embedded roles and source mapping

For a recognized embedded JS or condition role, use the same editor service as `eval:` Expression IntelliSense. Arbitrary JSON strings are not parsed as code. Reversible raw/decoded maps preserve quotes, escapes, newlines and unrelated source; invalid or unmappable boundaries prevent insertion. Native completion requires current captured source and authorized range.

Navigation opens only verified DocType and field references. No execution, save, auto-edit or live data discovery.

| Situation | Expected behavior |
|---|---|
| Unknown version/export | Withhold unsupported helper; do not expose Python members wholesale. |
| Unknown linked DocType | No invented document-field candidates. |
| Nested loop with same variable | Resolve inner and restored outer owners independently. |
| Raw block, comment or unrelated text | No expression-only suggestion. |
| Stale overlay, malformed escape or incomplete ambiguous scope | Reject stale/unprovable result or range. |

The examples illustrate source completion. Supported helpers and methods depend on the actual framework version and registry.

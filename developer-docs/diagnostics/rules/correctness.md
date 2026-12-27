# Frappe correctness diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

[Diagnostics reference](../README.md) · [Configuration and suppression](../configuration.md) · [DocType diagnostics](doctype.md) · [Hook diagnostics](hooks.md) · [API diagnostics](api.md) · [Transaction diagnostics](transactions.md) · [Code-quality diagnostics](quality.md)

These rules protect site isolation, object lifetime, correct document operations and framework extension boundaries. They are static checks, not proof that a runtime failure has occurred. All twelve are enabled and configurable by default; the individual severity and applicability are listed below.

## Source basis

Ten branches carry exact upstream selectors from the supplied Frappe Semgrep snapshot (commit `81a6e3d47a328249e8ddf04c586e493dd5553002`). The [pinned correctness YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/frappe_correctness.yml) could not be retrieved remotely; the actual supplied archive was inspected, along with the [upstream develop page](https://github.com/frappe/semgrep-rules/blob/develop/rules/frappe_correctness.yml). The two native rules (cached document mutation and child script placement) are identified as such; they are not attributed to upstream selectors. Official documentation and version-15 source branch references were inspected on 13 December 2026.

Branch links are version-specific, not immutable commit receipts. Examples are explanatory adaptations, not executed tests or guarantees for every customized runtime. The standalone local proxy implementation could not be retrieved; the public module declarations and upstream policy support only the verified local-target guidance below.

## Site and request boundaries

```mermaid
flowchart TD
    M[Imported module] --> F[Runtime function]
    A[Site A context] --> F
    B[Site B context] --> F
    F --> C[Current site cache and database]
    M -. Avoid storing evaluated site data .-> X[Shared process state]
```

The diagram illustrates the intended access lifetime rather than a claim that every deployment uses one shared worker. Each example below states its required context and the source supporting the proposed correction.

<a id="fr-cr-001"></a>
## Import-time site-bound state (FR-CR-001)

**Default:** Error · enabled · configurable.

Site-specific objects or values evaluated when a module or class is defined can be retained by the process and reused outside the site context that produced them. Read settings during the intended request or job, rather than storing evaluated site data as module state.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `site-bound-assignment` | PYTHON | not-test | any | any | `frappe-breaks-multitenancy` |

### Before and After

**What changes:** Move the settings read **inside `configured_country()`** instead of evaluating it at module import. The lookup runs when the function is called.

<details>
<summary>View original code</summary>

**Before**

```python
import frappe

country = frappe.get_cached_doc("System Settings").country

def configured_country():
    return country
```

</details>

**After — review the stated intent**

```python
import frappe

def configured_country():
    return frappe.get_cached_doc("System Settings").country
```

The upstream `frappe-breaks-multitenancy` rule in [the supplied correctness YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/frappe_correctness.yml) identifies site-dependent evaluation at import time. The [Frappe v15 initialization code](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py#L164-L245) initializes configuration, database and local state for a site. The [Caching guide](https://docs.frappe.io/framework/user/en/guides/caching) describes cached settings and their site isolation. The [v15 System Settings schema](https://github.com/frappe/frappe/blob/version-15/frappe/core/doctype/system_settings/system_settings.json#L124-L129) confirms the country field. This example intentionally reads the current site on each call; it is not an equivalent refactor if the application explicitly requires a frozen snapshot.

Invoke it only in an initialized site context.

### Detection and exclusions

Simple assignments evaluated in module or class bodies are examined outside the `not-test` exclusions. Recognized origins include database calls, get_all/get_list/get_doc/get_single/get_cached_doc, cache calls or references, get_meta/get_hooks, local members, conf/flags/lang, translation calls, flt and qb. Eager comprehension phases and the outer iterable of a generator count; deferred lambda/function/generator bodies do not. Class bodies nested inside functions, annotation-only and augmented assignments are outside the approved structural scope.

Verified shadows are excluded; exact bare unbound flt can be structural review. Multiple origins on one assignment retain separate evidence.

**Quick action:** Guidance only. Moving a value changes its lifetime and evaluation frequency. Highlight the first authored assignment target; suppression associates with the assignment start. See [configuration and suppression](../configuration.md) for exact policy syntax; the canonical ID above applies to this rule.

<a id="fr-cr-002"></a>
## Raw cache get/set (FR-CR-002)

**Default:** Warning · enabled · configurable.

**Current behavior:** Resolved raw cache get/set; exclude only proven site-scoped key from actual make_key contract and intentional known raw operation. Known unscoped key or unresolved namespace with proven raw call => review only, no multitenancy claim. Unknown receiver => partial. Do not infer unscoped from missing make_key spelling.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `raw-cache` | PYTHON | all | any | any | `frappe-cache-breaks-multitenancy` |

### Examples and limits

**Matching case:** Verified raw get of literal unprefixed site-specific key, review not proof of leak.

**Nonmatching or legitimate case:** Actual rate_limiter make_key + get, raw NX set on proven scoped key.

**Unknown context:** Unknown key provenance may emit review; no executable fix without independent proof.

**Additional verification examples:**

- Pinned make_key site-prefix and proven raw get/NX counter context excluded; unscoped resolved raw call is warning review, not leak proof. Unknown key may report review, no replace-cache-method. Atomic set and serialized set_value incompatible.

### Quick actions and suppression

replace-cache-method retains reviewed risk; require same key prefix, encoding/serialization, expiry, return, atomic operation and alias/effect proof; NX/counter or unknown => withheld. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `F:frappe/rate_limiter.py:55-61` — supplied v15 source snapshot.
- `F:frappe/rate_limiter.py:155-158` — supplied v15 source snapshot.
- `F:frappe/utils/redis_wrapper.py:41-74` — supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Caching guide](https://docs.frappe.io/framework/user/en/guides/caching)
- [v15 RedisWrapper](https://github.com/frappe/frappe/blob/version-15/frappe/utils/redis_wrapper.py#L25-L100)

<a id="fr-cr-003"></a>
## Child table mutation while iterating (FR-CR-003)

**Default:** Error · enabled · configurable.

Mutating the collection currently being traversed can skip rows or make iteration grow. Keep row selection separate from structural modification.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `iteration-mutation` | PYTHON | doctype-tree | any | any | `frappe-modifying-child-tables-while-iterating` |

### Before and After

**What changes:** Collect matching rows into **`rows_to_remove`**, then remove them in a separate loop. This avoids mutating the child table while iterating over it.

<details>
<summary>View original code</summary>

**Before**

```python
# Inside a controller with an items child table.
for row in self.items:
    if row.qty == 0:
        self.remove(row)
```

</details>

**After — review the stated intent**

```python
# Select the rows first; then remove them using the parent API.
rows_to_remove = [row for row in self.items if row.qty == 0]
for row in rows_to_remove:
    self.remove(row)
```

Upstream `frappe-modifying-child-tables-while-iterating` flags this shape. [Python iteration guidance](https://docs.python.org/3/tutorial/controlflow.html#for-statements) recommends traversing a copy or building another collection rather than changing the active collection. [Frappe v15 BaseDocument.remove](https://github.com/frappe/frappe/blob/version-15/frappe/model/base_document.py#L286-L294) removes the row from its parent field and renumbers remaining indexes. The example uses a fixed selection and a stable predicate. For append operations, similarly collect row values before appending; preserve business ordering and validate the document through its normal lifecycle.

No extra save or commit is implied.

### Detection and exclusions

Within a doctype-tree Python file, match a synchronous loop over direct self.field and calls self.append or self.remove in its repeated body. Append must target the same known field; a different proven field is clean, unknown field is partial. Remove from a proven different table is clean; uncertain row origin can retain a structural warning with partial coverage. Verified non-table schema is excluded; unknown schema can retain structural review.

Copied iterables, loop else, nested deferred functions and unrelated paths are excluded.

**Quick action:** Guidance only; no automatic list-copy rewrite. Highlight mutation callee and anchor its call start. Review row order, index changes and evaluation effects. See [configuration and suppression](../configuration.md) for exact policy syntax; the canonical ID above applies to this rule.

<a id="fr-cr-004"></a>
## Duplicate dictionary key (FR-CR-004)

**Default:** Error · enabled · configurable.

A repeated dictionary key can silently discard an earlier value. The effective value may be different from the one a reader expects.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `duplicate-key` | PYTHON | all | any | any | `frappe-same-key-assigned-twice` |

### Before and After

**What changes:** Remove the duplicate `"status": "Open"` entry; retain **`"status": "Closed"`** only if Closed is the intended final filter.

<details>
<summary>View original code</summary>

**Before**

```python
filters = {"status": "Open", "status": "Closed"}
```

</details>

**After — review the stated intent**

```python
# If the intended final filter is Closed:
filters = {"status": "Closed"}
```

Upstream `frappe-same-key-assigned-twice` calls repeated keys a potential bug. The [Python dictionary display contract](https://docs.python.org/3/reference/expressions.html#dictionary-displays) specifies that the later equal key value wins. In this example the earlier key and value are pure literals and their removal preserves the final mapping. If both values were intended, redesign the filter explicitly; the rule cannot infer the intended condition. Earlier value evaluation, first key identity and insertion order may matter for other dictionaries.

### Detection and exclusions

Check literal dictionaries, verified dict/_dict pair constructors, including the upstream direct-tuple-argument shape even if the call is not a valid runtime constructor. Safe decoded builtin keys use Python equality, including 1/True/1.0; repeated structural expressions are review matches only. Unknown unpack is partial, custom shadows excluded. Report each later occurrence; preserve previous key locations and keep proven prefix findings when the 4096-entry bound is reached.

**Quick action:** `frappe.fix.remove-duplicate-key`: reviewed indexed choice, only equal-literal-key. Reprove same container, key equality, key identity/type, insertion order and pure earlier key/value evaluation; reject unknown spreads, lost comments or unsupported constructors. No Fix All. Highlight and suppress at the later key. See [configuration and suppression](../configuration.md) for exact policy syntax; the canonical ID above applies to this rule.

<a id="fr-cr-005"></a>
## Global Redis flush (FR-CR-005)

**Default:** Error · enabled · configurable.

A global Redis flush removes unrelated keys as well as the application’s cache. A shared cache service can contain entries for multiple sites. Prefer a precise invalidation operation when the intended task is to invalidate one known application key.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `redis-flush` | PYTHON | all | any | any | `frappe-redis-flush` |

### Before and After

**What changes:** `flushall()` → **`delete_value("my_app:summary")`** — invalidate only the identified application-owned entry if that is the intended effect. Do not execute the original global flush.

<details>
<summary>View original code</summary>

**Before**

```python
# Dangerous example: do not execute.
frappe.cache.flushall()
```

</details>

**After — review the stated intent**

```python
# If only this known application-owned cache entry needs invalidation:
frappe.cache.delete_value("my_app:summary")
```

Upstream `frappe-redis-flush` flags flushall; [Redis FLUSHALL documentation](https://redis.io/docs/latest/commands/flushall/) confirms its server-wide scope. Frappe’s [Caching guide](https://docs.frappe.io/framework/user/en/guides/caching) describes targeted invalidation, and [v15 delete_value](https://github.com/frappe/frappe/blob/version-15/frappe/utils/redis_wrapper.py#L125-L142) builds the site-aware key and removes its local cache entry. The replacement is for the stated one-key intention only, not equivalent to a global flush. The extension deliberately declines the upstream suggestion to use flushdb: that operation also destroys unrelated keys within its selected Redis database.

For a genuine maintenance-wide reset, follow a separate authorized operational procedure.

### Detection and exclusions

Match zero-argument flushall on a verified Frappe cache proxy, factory result or stable alias. Calls with arguments, flushdb, unrelated Redis objects and known shadows are outside this branch. Unknown receiver origin is partial. A finding does not imply that any data has already been removed.

**Quick action:** Guidance only. No executable flush, command, or flushall-to-flushdb replacement. Highlight the method name; suppress at call start only for a documented, reviewed exception. See [configuration and suppression](../configuration.md) for exact policy syntax; the canonical ID above applies to this rule.

<a id="fr-cr-006"></a>
## Overwrite Frappe local proxy (FR-CR-006)

**Default:** Error · enabled · configurable.

Replacing a module-level proxy breaks its connection to site-local state. If replacing a local state object is genuinely required, update the verified local target rather than the shared module attribute. Prefer narrowly scoped application state where possible.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `proxy-assignment` | PYTHON | all | any | any | `frappe-overriding-local-proxies` |

### Before and After

**What changes:** `frappe.flags` → **`frappe.local.flags`** — review the actual mapping and lifetime before intentionally replacing it.

<details>
<summary>View original code</summary>

**Before**

```python
# In an initialized site context; replacement is intentional.
frappe.flags = prepared_flags
```

</details>

**After — review the stated intent**

```python
# Only after validating the actual flags mapping and lifetime:
frappe.local.flags = prepared_flags
```

Upstream `frappe-overriding-local-proxies` advises using the actual local attribute. [Frappe v15 initialization](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py#L164-L209) declares the flags proxy and initializes the corresponding local object. This example assumes the caller has already constructed an appropriate complete flags mapping and explicitly intends to replace it, not that replacing framework flags is a general best practice.

Do not overwrite framework defaults merely to set an application flag. Verify the matching local target for the installed release; not every protected name should be assigned by application code.

### Detection and exclusions

Simple direct assignment on a proven Frappe module or alias to exactly db, qb, conf, form, form_dict, request, response, session, user, flags, error_log, debug_log, message_log or lang. Nested member writes, frappe.local attributes, setattr and augmented assignments are excluded. Each explicit protected target is distinct; unknown module provenance is partial. Imported-object mutation may independently trigger FR-CR-010.

**Quick action:** `frappe.fix.use-local-proxy`: reviewed edit without choice, requires proven actual local mapping and intended lifetime, exact target and RHS preservation; reject complex multi-target writes. No Fix All. Highlight attribute token and associate suppression with assignment start. See [configuration and suppression](../configuration.md) for exact policy syntax; the canonical ID above applies to this rule.

<a id="fr-cr-007"></a>
## Incorrect query builder ordering (FR-CR-007)

**Default:** Error · enabled · configurable.

**Current behavior:** Gate actual QB binding and direction semantics on exact pinned PyPika dependency source; no v15 certification from conventional ordering spelling. Block executable predicate for unverified captured dependency; record unavailable branch.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `orderby-order` | PYTHON | all | any | any | `frappe-qb-incorrect-order-usage` |

### Examples and limits

**Matching case:** Future fixture proven invalid positional direction under pinned signature.

**Nonmatching or legitimate case:** A legitimate positional column named asc/desc or actual valid order=.

**Unknown context:** Dependency commit 7ef6e40215d46cd531e8c4e58650b84c11abbd04 unavailable here => partial.

### Quick actions and suppression

keyword-orderby withheld until exact dependency and effect proof. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/pyproject.toml` lines 26–26 (SHA-256 `32ed43ebbf589bbcceb602ff3828dbd59fd6e20aa1197aaf6d5453af84907d5a`).
- `frappe-version-15/frappe/utils/user.py` lines 318–324 (SHA-256 `6490778293b00ae8114a51d4f0678c32a34135bb5187a8871f79a21fa3204ae2`).
- `frappe-version-15/frappe/utils/global_search.py` lines 493–500 (SHA-256 `b125c91fdbd04df377fcf7e629769c7fadb9943da5388818e1bd3b4e0f531fc6`).
- `erpnext-version-15/erpnext/manufacturing/doctype/bom/bom.py` lines 1295–1304 (SHA-256 `d25f663ac6f54b4cbe2d7db3dcb4dcf06e866e51ed28d656f91e343c6109b5dc`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Query Builder guide](https://docs.frappe.io/framework/user/en/api/query-builder)
- [v15 builder source](https://github.com/frappe/frappe/blob/version-15/frappe/query_builder/builder.py)

<a id="fr-cr-008"></a>
## Global cur_frm usage (FR-CR-008)

**Default:** Information · enabled · configurable.

**Current behavior:** Retain proven global cur_frm read/use review; known form ownership/lifetime is guidance, not universal defect. Unrelated lexical binding excluded.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `global-cur-frm` | JAVASCRIPT | all | any | any | `frappe-cur-frm-usage` |

### Examples and limits

**Matching case:** Resolved global use => info.

**Nonmatching or legitimate case:** Lexically shadowed cur_frm or actual form parameter excluded.

**Unknown context:** Unknown form ownership/lifetime => action withheld; unknown binding partial.

### Quick actions and suppression

replace-cur-frm only unique verified equivalent form binding, no writes or async ambiguity; preserve shorthand key. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `erpnext-version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.js` lines 1–12 (SHA-256 `90557523fa8d31474687962113796cafd1b4df77a7492f4cc186d23cf0aebca5`).
- `erpnext-version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.js` lines 780–792 (SHA-256 `90557523fa8d31474687962113796cafd1b4df77a7492f4cc186d23cf0aebca5`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Form Scripts guide](https://docs.frappe.io/framework/user/en/api/form)

<a id="fr-cr-009"></a>
## Immediately invoked debounce (FR-CR-009)

**Default:** Information · enabled · configurable.

**Current behavior:** Retain immediate invocation of proven debounce wrapper as lifetime review, not automatic failure; one-shot delay may be intentional. No repeated-event proof claim.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `debounce-call` | JAVASCRIPT | all | any | any | `frappe-incorrect-debounce` |

### Examples and limits

**Matching case:** Verified immediate debounce call => info.

**Nonmatching or legitimate case:** Stored reused wrapper or unrelated function excluded.

**Unknown context:** Unknown binding => partial; frequency not inferred.

### Quick actions and suppression

No lifetime extraction or this/arguments rewrite. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/public/js/frappe/utils/utils.js` lines 906–920 (SHA-256 `66ace6d5612e064b9be7e223007642cba5e8085320379b4995c77573aa155572`).
- `frappe-version-15/frappe/public/js/frappe/form/form.js` lines 35–44 (SHA-256 `510ecac7fb3190a651b4b5586328d69be85786e0335898d35c2ec821a91b1f04`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Frappe v15 debounce implementation](https://github.com/frappe/frappe/blob/version-15/frappe/public/js/frappe/utils/utils.js#L853-L867)

<a id="fr-cr-010"></a>
## Runtime monkey patch (FR-CR-010)

**Default:** Warning · enabled · configurable.

**Current behavior:** Keep proven imported external object mutation, bounded depth and existing test exclusions. Exclude unrelated local/instance mutation and shadowed imports; intentional adapters remain review, not universally prohibited.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `monkey-patch` | PYTHON | not-test | any | any | `frappe-monkey-patching-not-allowed` |

### Examples and limits

**Matching case:** Proven imported module member assignment => review.

**Nonmatching or legitimate case:** Ordinary local object field or shadowed import excluded.

**Unknown context:** Unknown imported target => partial.

### Quick actions and suppression

No automatic hook conversion. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/query_builder/__init__.py` lines 1–23 (SHA-256 `8638bd0ff4301cbfea0b3bafc7ad20538af15ecb36d2a37c2ab8b5906dd40ab1`).
- `frappe-version-15/frappe/query_builder/terms.py` lines 40–48 (SHA-256 `790f8de99368c5a597f5df21812d94c77fd3cf324f0341f1e732630349271b2c`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Hooks guide](https://docs.frappe.io/framework/user/en/python-api/hooks#crud-events)
- [Frappe v15 ToDo controller](https://github.com/frappe/frappe/blob/version-15/frappe/desk/doctype/todo/todo.py#L35-L66)

<a id="fr-cr-011"></a>
## Cached document mutation (FR-CR-011)

**Default:** Warning · enabled · configurable.

A document obtained through the cache may be reused by other reads. Treat it as read-oriented data; use a fresh document for an intentional mutation.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `cached-doc-mutation` | PYTHON | all | any | any | — |

### Before and After

**What changes:** `get_cached_doc` → **`get_doc`** — obtain a fresh document for the proposed mutation; retain the other statements.

<details>
<summary>View original code</summary>

**Before**

```python
def prepare_description(name, description):
    doc = frappe.get_cached_doc("ToDo", name)
    doc.description = description
    return doc
```

</details>

**After — review the stated intent**

```python
def prepare_description(name, description):
    doc = frappe.get_doc("ToDo", name)
    doc.description = description
    return doc
```

This is a native extension rule, not an upstream Semgrep selector. The [Document API](https://docs.frappe.io/framework/user/en/api/document#frappeget_cached_doc) distinguishes cached retrieval from normal get_doc; [v15 get_cached_doc](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py#L1119-L1135) returns the retrieved document and caches newly loaded objects. [v15 RedisWrapper](https://github.com/frappe/frappe/blob/version-15/frappe/utils/redis_wrapper.py#L49-L100) also uses request-local cached values. These sources justify avoiding mutation of a potentially shared object. The example prepares an unsaved edit; it does not insert, save or authorize anything. Persistence and permission checks belong to the actual application workflow.

A fresh load changes timing and potentially the data observed by aliases.

### Detection and exclusions

Track proven cached document origin, stable aliases and known child relationships. Report attribute/item assignments, augmented writes, deletes and recognized mutators on proven objects. Reads, variable rebinding, unrelated methods and fresh document origin are clean. Unknown escape, receiver or join is partial; no claim that every mutation reaches Redis or the database.

**Quick action:** `frappe.fix.use-fresh-document`: reviewed edit, no choice or Fix All. Reprove the exact origin, compatible overload and all affected uses/aliases; reject shared escaping or ambiguous origins and cache-dependent reads. Highlight mutation target or callee; suppress at operation start. See [configuration and suppression](../configuration.md) for exact policy syntax; the canonical ID above applies to this rule.

<a id="fr-cr-012"></a>
## Child table script placement (FR-CR-012)

**Default:** Warning · enabled · configurable.

Child-table handlers execute in the parent form context. Put a handler in the script loaded for its intended parent, instead of relying on a child DocType’s own script being loaded.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `child-form-script` | JAVASCRIPT | all | doctype-script | any | — |

### Before and After

**What changes:** Move the handler from `sales_invoice_item.js` to **`sales_invoice.js`**, the verified parent form script. The handler body does not change.

<details>
<summary>View original code</summary>

**Before**

```javascript
// Example: sales_invoice_item.js (child DocType own script)
frappe.ui.form.on("Sales Invoice Item", {
    qty(frm, cdt, cdn) {
        frm.refresh_field("items");
    }
});
```

</details>

**After — review the stated intent**

```javascript
// Example: sales_invoice.js (verified parent form script)
frappe.ui.form.on("Sales Invoice Item", {
    qty(frm, cdt, cdn) {
        frm.refresh_field("items");
    }
});
```

This native placement rule is supported by the [Form Scripts guide, Child Table Events](https://docs.frappe.io/framework/user/en/api/form#child-table-events), which demonstrates a child registration in the parent script and identifies frm, cdt and cdn. The v15 ERPNext [Sales Invoice schema](https://github.com/frappe/erpnext/blob/version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.json#L722-L733) declares items as a Table of Sales Invoice Item, and its [child schema](https://github.com/frappe/erpnext/blob/version-15/erpnext/accounts/doctype/sales_invoice_item/sales_invoice_item.json#L984-L996) declares istable=1. Verify the actual owning parent and table field in the indexed schema. The registration target remains the child, not the parent.

If multiple parents use that child, plan where the handler should load and avoid duplicate registration. Do not move code from an installed upstream app merely to satisfy a local warning.

### Detection and exclusions

Requires verified actual doctype-script role, PRESENT target with istable=true, and the exact indexed own script of that same child. Parent script, regular own script, shared script or another child’s own script do not match this branch. A basename or pathless snippet is insufficient. Unknown role/schema is partial; missing/uninstalled target belongs to FR-DT-001. Parent list is advice only, not required to report proven placement.

**Quick action:** Guidance/navigation only; no file move, deletion, rename or generation. Highlight registration target literal (or actual argument); suppress at call start. See [configuration and suppression](../configuration.md) for exact policy syntax; the canonical ID above applies to this rule.

## Related rules

Use the [DocType guide](doctype.md) for wrong table fields, the [Hook guide](hooks.md) for extension-point registrations, the [Transaction guide](transactions.md) for persistence and scheduling, and the [API guide](api.md) for version and callable availability. A clean result for one concern is not a guarantee that another concern is safe.

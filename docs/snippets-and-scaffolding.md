# Snippets and scaffolding

[Documentation home](index.md) · [Editor intelligence](editor-intelligence.md) · [Commands and settings](reference.md) · [Developer contracts](../developer-docs/snippets-and-scaffolding.md)

Standard Python, JavaScript, JSON, hooks and fixture templates are provided as **native VS Code snippets** (`contributes.snippets`): start typing a Frappe snippet prefix inside any supported Python, JavaScript or JSON file and press `Tab` to expand inline with native editable tab stops, indentation and newline preservation.

For multi-file and schema-driven code generation, run the explicit scaffold commands from the Command Palette or **Frappe: Show Quick Menu** - each shows VS Code's native Refactor Preview (`WorkspaceEdit` with confirmation) before writing:

- **Frappe: New Patch** (`frappe-vscode.newPatch`)
- **Frappe: New Whitelisted API / Background Job** (`frappe-vscode.newWhitelistedApi`)
- **Frappe: New Scheduled Job** (`frappe-vscode.newScheduledJob`)
- **Frappe: Generate TypeScript Interface (.d.ts)** (`frappe-vscode.generateTypeScriptInterface`)
- **Frappe: Generate Fixture Filter Snippet** (`frappe-vscode.generateFixturesSnippet`)

Native snippet prefixes:
- **Python (25):** `fwhitelist`, `fwhitelist_guest`, `fgetlist`, `fgetall`, `fqb`, `fqbquery`, `fdbsql`, `fdbget`, `fdbset`, `fdbsetsingle`, `fgetdoc`, `fnewdoc`, `fdocclass`, `fsubmithooks`, `fenqueue`, `freport`, `fmappeddoc`, `ftest`, `fdocevents`, `fscheduler`, `fcron`, `foverride_method`, `foverride_class`, `fextend_class`, `ffixtures`
- **JavaScript (8):** `fform`, `fcall`, `fxcall`, `ffrmcall`, `fdbget`, `fdblist`, `fbtn`, `fbtng`
- **JSON (5):** `ffield`, `fdepends`, `fperm`, `freportjson`, `fdoctype`

Note: JavaScript snippets that use `await` (`fxcall`, `fdbget`, `fdblist`) require an `async` function scope (such as `async refresh(frm)`). In Python, `fqb` expands to PyPika (`frappe.qb.DocType` / `frappe.qb.from_`), while `fqbquery` provides `frappe.qb.get_query`; `fextend_class` is for Frappe v16+ only; `fdocevents`, `fscheduler`, and `fcron` insert full top-level declarations (merge into existing dicts if already present in `hooks.py`).

Expansion or preview never executes code, runs a migration, installs an app, accesses a live site or certifies permissions. Review generated stubs before committing or executing them.

**In this guide**

- [Patch scaffold](#patch-scaffold)
- [JavaScript templates](#javascript-templates)
- [Python templates](#python-templates)
- [JSON templates](#json-templates)
- [Hooks and fixtures](#hooks-and-fixtures)
- [Advanced scaffolds](#advanced-scaffolds)
- [Before accepting an insertion](#before-accepting-an-insertion)


## Patch scaffold

Select app, version/package, name and registration phase. Review the sanitized module identity, exact stub, directory/package prerequisites and registration diff before confirmation. The example normalizes ` Add status ` to `alpha.patches.v1.add_status`:

```python
"""Patch: alpha.patches.v1.add_status - Add status."""

import frappe

def execute():
	# Ensure idempotency so re-running `bench migrate` is safe
	pass
```

The preview inserts the registration in the selected phase. Existing valid patch is open-only; a unique matching registration may permit creating only the missing module/package. Ambiguous, repeated, inline or conflicting phase/suffix registration denies the plan. Legacy post-phase conversion is separately reviewed.

A patch scaffold uses at most six ordered operations and four file targets; it updates the registration last. Partial outcomes are reported; no automatic retry or migration. Pending-save is distinct from committed source. Cleanup, if permitted, is separately identity-bound.

Use [Bench maintenance](bench-and-sites.md) for explicit migration.

## JavaScript templates

### Form registration

At a suitable statement location choose the full block. Within an existing handler object use handler-key completion, not another registration. Example:

```javascript
frappe.ui.form.on("Alpha Order", {
	refresh(frm) {
		
	},
	validate(frm) {
		
	},
});
```

Native tab order: doctype → refresh body → validate body → final.

### Server calls

The callback receives the response envelope; the qualified xcall resolves its message directly. Choose callback in synchronous scope, await only in a qualified async scope. Editable arguments do not imply endpoint permission. A controller method needs a proven controller receiver.

```javascript
frappe.call({
	method: "alpha.api.submit_order",
	args: { name: frm.doc.name },
	callback(r) {
		const result = r.message;
	},
});
```

Native tab order: method → args → callback body → final.

```javascript
frappe.call("alpha.api.submit_order", { name: frm.doc.name }, (r) => {
	const result = r.message;
});
```

Native tab order: method → args → callback body → final.

```javascript
const r = await frappe.call({
	method: "alpha.api.submit_order",
	args: { name: frm.doc.name },
});
const result = r.message;
```

Native tab order: method → args → result → final.

```javascript
const result = await frappe.xcall("alpha.api.submit_order", { name: frm.doc.name });
```

Native tab order: method → args → result → final.

```javascript
frappe.xcall("alpha.api.submit_order", { name: frm.doc.name }).then((result) => {
	
});
```

Native tab order: method → args → body → final.

```javascript
frm.call("approve", { name: frm.doc.name }, (r) => {
	const result = r.message;
});
```

Native tab order: method → args → callback body → final.

### Client database helpers

Select a proven DocType, filters and field names. `get_value` callback consumes the message value; await returns a response from which the message is read. `get_list` resolves the rows directly, not a response.message array. Use a bounded list and preserve child/Single roles; no substitute `get_all` or guessed parent. Examples:

```javascript
frappe.db.get_value("Alpha Order", { name: frm.doc.name }, "status", (value) => {
	
});
```

Native tab order: doctype → filters → field → body → final.

```javascript
const r = await frappe.db.get_value("Alpha Order", { name: frm.doc.name }, "status");
const value = r.message;
```

Native tab order: doctype → filters → field → value → final.

```javascript
const rows = await frappe.db.get_list("Alpha Order", {
	fields: ["name", "status"],
	filters: { status: "Open" },
	limit: 20,
});
```

Native tab order: doctype → fields → filters → limit → rows → final.

```javascript
frappe.db.get_list("Alpha Order", { fields: ["name"], filters: { status: "Open" }, limit: 20 }).then((rows) => {
	
});
```

Native tab order: doctype → fields → filters → limit → body → final.

### Custom buttons

Use a proven `frm` or a qualified explicit generic snippet. Translate literal label and group independently. The callback body is editable; expansion never presses the button or registers another event automatically.

```javascript
frm.add_custom_button(__("Review"), () => {
	
});
```

Native tab order: label → body → final.

```javascript
frm.add_custom_button(__("Review"), () => {
	
}, __("Actions"));
```

Native tab order: label → body → group → final.

## Python templates

### Whitelist boilerplate

Authenticated is the recommended/default variant. The example below checks ToDo read permission for that illustrative contract only; adapt authorization to actual accessed resources. A guest variant is separately explicit and is an exposure review, not safe merely because the generated comment says to validate inputs.

Source creation/append requires exact app, path, import binding, revision, conflict and host authorization checks. Clipboard or buffer insertion does not authorize that file effect.

```python
@frappe.whitelist()
def get_summary(name: str) -> dict:
	"""Whitelisted API endpoint."""
	frappe.has_permission("ToDo", "read", doc=name, throw=True)
	return {"ok": True, "name": name}
```

Native tab order: function → parameter → annotation → body → final.

```python
@frappe.whitelist(allow_guest=True)
def get_summary(name: str) -> dict:
	"""Whitelisted API endpoint."""
	# Guest-accessible endpoint: validate all inputs strictly
	return {"ok": True, "name": name}
```

Native tab order: function → parameter → annotation → body → final.

### ORM and Query Builder

Prefer the qualified permission-filtered `get_list` variant; use explicit finite page lengths. `get_all` bypasses permissions and must be selected explicitly; passing `ignore_permissions=False` is not a remedy under the documented v15 contract. Query Builder construction is not permission-filtered `get_list`; the read query template does not append execution. No raw SQL or mutation is added.

```python
rows = frappe.get_list("Alpha Order", fields=["name", "status"], filters={"status": "Open"}, limit_page_length=20)
```

Native tab order: doctype → fields → filters → limit → result → final.

```python
rows = frappe.get_all("Alpha Order", fields=["name", "status"], filters={"status": "Open"}, limit_page_length=20)
```

Native tab order: doctype → fields → filters → limit → result → final.

```python
query = frappe.qb.get_query("Alpha Order", fields=["name", "status"], filters={"status": "Open"}, limit=20)
```

Native tab order: doctype → fields → filters → limit → query → final.

### Database values

Read a scalar, mapping, filtered value or qualified Single value. Absence can return `None`; do not assume a result exists. Writes require explicit record and values; direct update bypasses document events and is not an application permission check.

Never generate broad empty filters, automatic commit or permission bypass. Single write uses the qualified dedicated API, not a guessed regular-record name.

```python
value = frappe.db.get_value("Alpha Order", name, "status")
```

Native tab order: doctype → name → field → result → final.

```python
values = frappe.db.get_value("Alpha Order", name, ["status", "customer"], as_dict=True)
```

Native tab order: doctype → name → fields → result → final.

```python
value = frappe.db.get_value("Alpha Order", {"name": name}, "status")
```

Native tab order: doctype → filters → field → result → final.

```python
value = frappe.db.get_value("Alpha Settings", None, "status")
```

Native tab order: doctype → field → result → final.

```python
frappe.db.set_value("Alpha Order", name, "status", "Closed")
```

Native tab order: doctype → name → field → value → final.

```python
frappe.db.set_value("Alpha Order", name, {"status": "Closed", "customer": customer})
```

Native tab order: doctype → name → values → final.

```python
frappe.db.set_single_value("Alpha Settings", "status", "Closed")
```

Native tab order: doctype → field → value → final.

### Documents

Existing regular and Single retrieval are different shapes. Construction via mapping/kwargs or `new_doc` is not retrieval. Prefer `new_doc` for a new regular document. No automatic insert/save/submit/commit. Retrieval is not proof of permission checking. Defaults may be applied if the developer later executes construction.

```python
doc = frappe.get_doc("Alpha Order", name)
```

Native tab order: doctype → name → doc → final.

```python
doc = frappe.get_doc("Alpha Settings")
```

Native tab order: doctype → doc → final.

```python
doc = frappe.get_doc({"doctype": "Alpha Order", "status": "Open"})
```

Native tab order: doctype → fields → doc → final.

```python
doc = frappe.get_doc(doctype="Alpha Order", status="Open")
```

Native tab order: doctype → fields → doc → final.

```python
doc = frappe.new_doc("Alpha Order", status="Open")
```

Native tab order: doctype → fields → doc → final.

### Controllers, jobs, reports, mapping, SQL and tests

Additional curated Python snippets cover multi-line boilerplate that developers write frequently:

- `fdocclass` — `Document` controller class with Frappe v16 `TYPE_CHECKING` / `from frappe.types import DF` annotations and `validate(self)`.
- `fsubmithooks` — `before_submit`, `on_submit`, and `on_cancel` lifecycle hooks with a reminder to avoid manual `frappe.db.commit()` and use `self.db_set()` post-write.
- `fqb` — PyPika query using `frappe.qb.DocType` and `frappe.qb.from_` (`.run(as_dict=True)`); use `fqbquery` if you specifically want `frappe.qb.get_query`.
- `fdbsql` — parameterized `frappe.db.sql` query using `%s` placeholders (never f-string interpolation).
- `fenqueue` — `frappe.enqueue` with `enqueue_after_commit=True` to prevent running before transaction commit.
- `freport` — Script Report boilerplate (`execute(filters=None)`, `get_columns`, `get_data`).
- `fmappeddoc` — `frappe.model.mapper.get_mapped_doc` conversion skeleton with `field_map`, `validation`, `condition`, and `postprocess`.
- `ftest` — Frappe v16 `IntegrationTestCase` stub with `EXTRA_TEST_RECORD_DEPENDENCIES` (plus a comment noting the v15 `FrappeTestCase` import).

## JSON templates

Native JSON snippets (`snippets/frappe-json.json`) focus on the metadata edits developers most commonly make by hand in VS Code:

- `ffield` — insert a DocField object with a selectable `fieldtype` (`Data`, `Link`, `Select`, `Check`, `Currency`, `Float`, `Int`, `Date`, `Datetime`, `Small Text`, `Table`, `Dynamic Link`, `Read Only`, `Section Break`, `Column Break`, `Tab Break`).
- `fdepends` — insert a `depends_on`, `mandatory_depends_on`, or `read_only_depends_on` `eval:doc.` expression.
- `fperm` — insert a `DocPerm` role row including `submit`, `cancel`, and `amend` flags.
- `freportjson` — insert a standard `Report` metadata JSON stub (`Script Report`, `Query Report`, or `Report Builder`).
- `fdoctype` — insert a minimal `DocType` metadata JSON stub with selectable `autoname` pattern and toggleable `is_submittable`, `issingle`, and `istable` flags.

## Hooks and fixtures

Review the verified package-root `hooks.py`. Full declarations require proven absence; existing literal registrations use additive edits, preserving comments, ordering and unrelated entries. Opaque expressions, ambiguous targets or conflicting keys require review. No automatic registration of an inferred handler.

### Document events

Choose DocType/event/handler in the correct versioned role. A wildcard or tuple key is not equivalent to separate keys. A scalar-to-list conversion preserves the original first and requires explicit preview. Duplicate requested registration is review/no-op, not removal of existing entries.

```python
doc_events = {
    "Alpha Order": {"validate": "alpha.events.validate_order"},
}
```

Native tab order: doctype → event → handler → final.

```python
doc_events = {
    "*": {"validate": "alpha.events.audit_all"},
}
```

Native tab order: event → handler → final.

```python
doc_events = {
    ("Alpha Order", "Alpha Return"): {"validate": "alpha.events.validate_order"},
}
```

Native tab order: doctype1 → doctype2 → event → handler → final.

```python
doc_events = {
    "Alpha Order": {"validate": ["alpha.events.validate_order", "alpha.events.audit_order"]},
}
```

Native tab order: doctype → event → handler1 → handler2 → final.

```python
def on_validate(doc, method):
    pass
```

Native tab order: function → body → final.

### Scheduler events

Choose supported frequency; long/yearly/maintenance variants only where qualified. Cron is a nested expression-to-handler-list map. Review actual schedule and timezone; generation does not activate a job. Never replace an existing frequency, add a fabricated queue key, or silently use a different frequency.

```python
scheduler_events = {
    "daily": ["alpha.jobs.refresh_cache"],
}
```

Native tab order: frequency → handler → final.

```python
scheduler_events = {
    "cron": {"0 3 * * *": ["alpha.jobs.refresh_cache"]},
}
```

Native tab order: expression → handler → final.

### Overrides and extensions

Review callable and controller/mixin roles. Override maps are scalar; extend uses ordered mixins only when actual version support is proven (withhold in v15 or unknown version). Do not convert override to extend automatically. A competing key or unproven effective order is review, not silent replacement.

```python
override_whitelisted_methods = {
    "frappe.client.get_value": "alpha.api.get_value",
}
```

Native tab order: original → replacement → final.

```python
override_doctype_class = {
    "Alpha Order": "alpha.overrides.AlphaOrder",
}
```

Native tab order: doctype → class → final.

```python
extend_doctype_class = {
    "Alpha Order": ["alpha.mixins.AuditMixin", "alpha.mixins.TagMixin"],
}
```

Native tab order: doctype → mixin1 → mixin2 → final.

### Fixtures

Select actual indexed DocType, app scope and reviewed filters. String and mapping entries, `dt`/`doctype` and qualified OR-only filters retain their roles. Blank/canceled input is not inferred ownership. The empty name-in list is a draft, not export-ready. Copy/insert configuration explicitly; export remains the authorized Bench Maintenance & Build operation.

```python
fixtures = ["Role"]
```

Native tab order: doctype → final.

```python
fixtures = [
    {"dt": "Custom Field", "filters": [["module", "in", ["Alpha Customizations"]]]},
]
```

Native tab order: doctype → field → operator → value → final.

```python
fixtures = [
    {"doctype": "Property Setter", "or_filters": [["name", "=", "reviewed-name"]]},
]
```

Native tab order: doctype → field → operator → value → final.

```python
fixtures = [
    {"dt": "Role", "filters": [["name", "in", []]]},
]
```

Native tab order: doctype → field → operator → values → final.

## Advanced scaffolds

### Matched endpoint and JS

Review one authenticated Python endpoint and matching argument/return contract. The Python source insertion/create/append is guarded; the matching JS is copied explicitly, never written to an arbitrary JS file. A proven compatible existing endpoint may allow copy-only. The typed examples check missing/invalid result and do not certify the remote contract. No automatic invocation.

```python
import frappe

@frappe.whitelist()
def get_summary(name: str) -> dict:
	"""Whitelisted API endpoint."""
	frappe.has_permission("ToDo", ptype="read", throw=True)
	return {"ok": True, "name": name}
```

```javascript
/** @type { {name: string} } */
const args = { name: frm.doc.name };
frappe.call({ method: "alpha.api.get_summary", args, callback(r) {
    /** @type { {ok: boolean, name: string} | null | undefined } */
    const result = r?.message;
    if (!result || typeof result.ok !== "boolean" || typeof result.name !== "string") {
        // Handle missing or invalid response.
        return;
    }
    // Use the reviewed response contract.
} });
```

```javascript
/** @type { {name: string} } */
const args = { name: frm.doc.name };
/** @type { {ok: boolean, name: string} | null | undefined } */
const result = await frappe.xcall("alpha.api.get_summary", args);
if (result && typeof result.ok === "boolean" && typeof result.name === "string") {
    // Use the reviewed response contract.
} else {
    // Handle missing or invalid response.
}
```

### Job handler and registration

Select unique handler, app/module, explicit frequency and queue. Use the version-specific frequency-to-queue mapping; a queue enumeration alone is insufficient. Review two target revisions and the additive registration. No automatic job execution, scheduler activation or migration. Partial effect is not rolled back automatically.

```python
def refresh_summary():
    """Scheduled job handler."""
    pass
```

```python
scheduler_events = {
    "daily": ["alpha.jobs.audit", "alpha.jobs.refresh_summary"],  # retain
}
```

### Generated TypeScript interfaces

Select the effective schema and inspect provenance, unknowns, naming collisions and output preview. The `.d.ts` is a generic partial document projection, not an API response guarantee. Properties are optional and nullable where absence/nullability is not disproven. Qualified Data/text/Link representations are strings; numeric fields require proven serialization, Check can be `0 | 1` only when qualified.

Table rows use resolved interfaces, unresolved representations use `unknown`. Select literals preserve qualified option spelling and escaping. No runtime imports or code are generated. Existing output is not blindly overwritten; a conflicting target requires review. Native Python generated annotation drift is a read-only comparison; only an explicitly qualified native generator may update its generated block.

No separate generator or diagnostic is implied.

## Before accepting an insertion

Check the version, current selection, exact identifiers, literal values and scope. A canceled or stale selection has no write effect. A preview is not authority to touch other files. The above qualified examples are not an exhaustive list.

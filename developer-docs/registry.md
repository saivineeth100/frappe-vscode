# Frappe API, Hooks & Version Registry — Developer Guide

This guide explains how `frappe-vscode` manages Frappe Python APIs, Document instance (`doc.*`) methods, JavaScript client APIs, `hooks.py` entries, lifecycle events, and multi-version Frappe support inside `python/frappe_engine/registry/`.

---

**In this guide**

- [1. Architecture Overview](#1-architecture-overview)
- [2. Core `StrEnum` Types](#2-core-strenum-types)
- [3. Managing Python API Methods](#3-managing-python-api-methods)
- [4. Managing JavaScript Client APIs](#4-managing-javascript-client-apis)
- [5. Managing `hooks.py` & Lifecycle Events](#5-managing-hookspy--lifecycle-events)
- [6. Managing Frappe Versions (Adding `prev` or `next` Versions)](#6-managing-frappe-versions-adding-prev-or-next-versions)
- [7. Registry-Driven Diagnostics & Quick Fixes](#7-registry-driven-diagnostics--quick-fixes)
- [8. Testing & Coverage Maintenance](#8-testing--coverage-maintenance)
- [Aliases, document receivers and editor hints](#aliases-document-receivers-and-editor-hints)
- [Related documentation](#related-documentation)


## 1. Architecture Overview

The registry is the **single source of truth** for deterministic language intelligence across the extension — including the version-qualified method completion inventory (`F021`) and diagnostic metadata. Consumers never maintain hardcoded method lists, hook names, or version checks—instead, they resolve a cached, immutable `VersionedRegistry` via `engine.get_registry()`.

```mermaid
flowchart TD
    subgraph Baseline["v16 Baseline Specs (python/frappe_engine/registry/)"]
        T["types.py<br/>StrEnums, Specs, Patches, VersionDelta"]
        C["constants.py<br/>Standard fields, Enum tuples, Kwarg meta"]
        DB["py_db.py<br/>frappe.db.*, frappe.qb.*"]
        CORE["py_core.py<br/>frappe.* top-level"]
        DOC["py_doc.py<br/>doc.* instance methods"]
        CP["py_client_perms.py<br/>client, permissions, share, api.v1/v2"]
        RU["py_runtime_utils.py<br/>realtime, jobs, email, utils"]
        JS["js_apis.py<br/>frappe.db/model/meta/router, frm.*, call"]
        HK["hooks.py<br/>hooks.py, doc_events, scheduler_events"]
    end

    subgraph Versions["Bidirectional Version Deltas (registry/versions/)"]
        V15["v15.py (prev)<br/>16 → 15"]
        V16["BASELINE_VERSION = 16"]
        V17["v17.py (next)<br/>16 → 17"]
        V16 -.-> V15
        V16 -.-> V17
    end

    Baseline --> RES["resolver.py<br/>get_registry(version) → VersionedRegistry"]
    Versions --> RES
    RES --> ENG["FrappeEngine.get_registry()"]

    ENG --> PA["parso_analyzer.py"]
    ENG --> JSA["js_analyzer.py"]
    ENG --> HE["hooks_evaluator.py"]
    ENG --> SM["schema_merger.py"]
    ENG --> ST["semantic_tokens.py"]
    ENG --> VAL["diagnostics/service.py"]
    ENG --> LSP["lsp_server.py & completion handlers"]
```

### Package Layout

| File | Responsibility |
| --- | --- |
| `python/frappe_engine/registry/types.py` | `StrEnum` definitions, `FrappeVersion` parser, spec dataclasses (`MethodSpec`, `DocMethodSpec`, `JSMethodSpec`, `HookSpec`, `EventSpec`), `DeprecationInfo`, `RemovalInfo`, surgical `*Patch` types, and `VersionDelta` |
| `python/frappe_engine/registry/constants.py` | Standard/child/tree/layout DocType fields, `ENQUEUE_FRAMEWORK_KWARGS`, `KWARG_COMPLETION_META`, `PERMISSION_TYPES`, `QUEUE_NAMES`, `DOCFIELD_MUTABLE_PROPERTIES`, `DEFAULT_REGISTRY_FLAGS` |
| `python/frappe_engine/registry/py_db.py` | Baseline `frappe.db.*` and `frappe.qb.*` method specs |
| `python/frappe_engine/registry/py_core.py` | Baseline top-level `frappe.*` method specs |
| `python/frappe_engine/registry/py_doc.py` | Baseline `doc.*` Document instance method specs |
| `python/frappe_engine/registry/py_client_perms.py` | Baseline `frappe.client.*`, `frappe.permissions.*`, `frappe.share.*`, `frappe.api.v1/v2.*` method specs |
| `python/frappe_engine/registry/py_runtime_utils.py` | Baseline `frappe.realtime.*`, `frappe.utils.background_jobs.*`, `frappe.email.*`, and DocType/Filter-aware `frappe.utils.*` method specs |
| `python/frappe_engine/registry/js_apis.py` | Baseline client-side JS API specs (`frappe.db.*`, `frappe.call/xcall`, `frappe.model.*`, `frappe.meta.*`, `frappe.ui.form.*`, `frm.*`, `frappe.router.*`) and `JS_LIFECYCLE_EVENT_SPECS` |
| `python/frappe_engine/registry/hooks.py` | Baseline `HOOK_SPEC_LIST`, `DOC_EVENT_CATALOG`, and `SCHEDULER_EVENT_CATALOG` |
| `python/frappe_engine/registry/resolver.py` | Bidirectional delta graph resolver, patch applier, immutable `VersionedRegistry` view, derived sets, and `@lru_cache` lookup (`get_registry`, `build_registry`) |
| `python/frappe_engine/registry/versions/__init__.py` | `BASELINE_VERSION = 16` and registered `VERSION_DELTAS` tuple |
| `python/frappe_engine/registry/versions/_template.py` | Copy-ready examples for authoring `prev` (v15) and `next` (v17) deltas |
| `python/frappe_engine/registry/__init__.py` | Public package exports (`DEFAULT_REGISTRY`, `VersionedRegistry`, `get_registry`, `build_registry`, enums, specs, patches, constants) |

---

## 2. Core `StrEnum` Types

Always use the `StrEnum` types from `frappe_engine.registry` rather than raw strings when adding specs, patches, or analyzer rules. Because they inherit from `str`, they remain JSON- and LSP-friendly while giving full static type checking.

| Enum | Values | Used For |
| --- | --- | --- |
| `ArgRole` | `DOCTYPE`, `SINGLE_DOCTYPE`, `FIELD`, `FIELDS`, `FILTERS`, `TABLE_FIELD`, `FIELD_VALUE_MAP`, `CHILD_ROW_DICT`, `DOCNAME`, `CALLABLE`, `CALLABLE_ARGS`, `DOC_METHOD`, `SQL_QUERY`, `ORDER`, `HOOK_NAME`, `PERMISSION_TYPE`, `QUEUE`, `PRINT_FORMAT`, `DOCFIELD_PROPERTY`, `ROUTE` | Semantic meaning of positional/keyword/object arguments |
| `HookShape` | `DOC_EVENTS`, `DOCTYPE_CLASS_MAP`, `DOCTYPE_CALLABLE_MAP`, `DOCTYPE_ASSET_MAP`, `WHITELISTED_OVERRIDE_MAP`, `SCHEDULER_EVENTS`, `FIXTURES`, `CALLABLE`, `ASSET`, `DOCTYPE_LIST`, `METADATA` | Structural validation, evaluation, semantic tokens, and completion in `hooks.py` |
| `CompletionGroup` | `ORM`, `DOCTYPE`, `CALLABLE`, `NONE` | Dynamic routing in `FunctionCallRouter` (`ORM` → `GetListSuggestionHandler`, `DOCTYPE` → `QueryBuilderDocTypeSuggestionHandler`) |
| `JSScope` | `FRAPPE`, `FRM`, `MODEL`, `META`, `ROUTER`, `UI` | Namespace grouping and derived sets for JS APIs |
| `PermissionType` | `READ`, `WRITE`, `CREATE`, `DELETE`, `SUBMIT`, `CANCEL`, `AMEND`, `PRINT`, `EMAIL`, `REPORT`, `IMPORT`, `EXPORT`, `SHARE`, `SELECT` | Autocompletion for `ArgRole.PERMISSION_TYPE` |
| `QueueName` | `DEFAULT`, `SHORT`, `LONG` | Autocompletion for `ArgRole.QUEUE` |
| `DocFieldProperty` | `REQD`, `READ_ONLY`, `HIDDEN`, `OPTIONS`, `LABEL`, `DESCRIPTION`, `DEFAULT`, `DEPENDS_ON`, `MANDATORY_DEPENDS_ON`, `READ_ONLY_DEPENDS_ON`, `IN_LIST_VIEW`, `BOLD`, `PRECISION`, `PERMLEVEL` | Autocompletion for `ArgRole.DOCFIELD_PROPERTY` (e.g., `frm.set_df_property`) |

---

## 3. Managing Python API Methods

### Adding a Python API (`MethodSpec`)

Pick the domain module that owns the API (`py_db.py`, `py_core.py`, `py_client_perms.py`, or `py_runtime_utils.py`) and add a `MethodSpec`:

```python
MethodSpec(
    name="frappe.db.set_single_value",
    args=(
        ArgSpec(ArgRole.SINGLE_DOCTYPE, pos=0, kwargs=("doctype",), semantic_kind="SingleDocType"),
        ArgSpec(ArgRole.FIELD_VALUE_MAP, pos=1, kwargs=("fieldname", "field"), semantic_kind="FieldName(ref=doctype) | FieldValueMap(ref=doctype)"),
    ),
    kwargs=("doctype", "fieldname", "value", "modified", "modified_by", "update_modified", "debug"),
    completion_group=CompletionGroup.ORM,
    summary="Set field value of Single DocType.",
    signature="def set_single_value(doctype: str, fieldname: str | dict, value=None, ...)",
    source_ref="frappe/database/database.py:917",
)
```

Key flags & conventions:
- **Single DocTypes**: Use `ArgRole.SINGLE_DOCTYPE` (not `ArgRole.DOCTYPE`). For a proven Single-only argument role, filter completion candidates to `issingle == 1`. The declaration supplies evidence for `FR-DT-004` and `FR-DT-006`; each rule must independently prove the actual incompatible operation and applicable version.
- **Field / Dict value maps**: Use `ArgRole.FIELD_VALUE_MAP` when an argument accepts either a single fieldname string or a `{fieldname: value}` dict (e.g. `frappe.db.set_value`, `doc.db_set`). **Never** attach `ArgRole.FIELD_VALUE_MAP` to a nested `{docname: {field: val}}` mapping like `frappe.db.bulk_update`, or docname keys will be validated as field names.
- **Keyword arguments**: Add any new kwarg names to `KWARG_COMPLETION_META` in `constants.py` so they appear in keyword completions.
- **Deprecating a kwarg**: Add an entry to `deprecated_kwargs`:
  ```python
  deprecated_kwargs=(
      ("limit_start", DeprecationInfo(since="16", reason="Legacy pagination offset", replaced_by="offset")),
  ),
  ```
  This marks the kwarg deprecated for completion and supplies metadata for `FR-API-003`. A reviewed rename is available only when the actual bound argument and replacement semantics are proven.
- **Return-type tracking**: Set `returns_doc=True` for APIs that return a `Document` instance (`frappe.get_doc`, `frappe.get_lazy_doc`, `frappe.get_single`, etc.) so `doc.<field>` completions and semantic tokens resolve automatically.
- **Performance rule (what NOT to add)**: Do **not** register hot primitive utilities (`frappe.cint`, `frappe.utils.flt`, `frappe.utils.nowdate`, etc.) or date functions whose `dt` parameter is a `datetime` (`frappe.utils.get_first_day`). Only register methods with Frappe semantic roles, deprecation/removal tracking, or special behavioral flags (`is_commit`, `n_plus_one_in_loop`).

### Adding a Document Instance Method (`doc.*`)

Add a `DocMethodSpec` in `python/frappe_engine/registry/py_doc.py`:

```python
DocMethodSpec(
    name="append",
    args=(
        ArgSpec(ArgRole.TABLE_FIELD, pos=0, kwargs=("key",), semantic_kind="TableFieldName(ref=self.doctype)"),
        ArgSpec(ArgRole.CHILD_ROW_DICT, pos=1, kwargs=("value",), semantic_kind="ChildRowDict(ref=self.doctype.key.options)"),
    ),
    kwargs=("key", "value", "position"),
    returns_child_doc=True,
    summary="Append an item to a child table.",
)
```

`semantic_tokens.py` automatically highlights fields and child-row keys for every `DocMethodSpec` in `reg.doc_methods`.

---

## 4. Managing JavaScript Client APIs

Add a `JSMethodSpec` in `python/frappe_engine/registry/js_apis.py`:

```python
JSMethodSpec(
    name="frm.add_child",
    scope=JSScope.FRM,
    args=(
        JSArgSpec(ArgRole.TABLE_FIELD, pos=0, semantic_kind="TableFieldName(ref=frm.doctype)"),
        JSArgSpec(ArgRole.CHILD_ROW_DICT, pos=1, table_arg_pos=0, semantic_kind="ChildRowDict(ref=frm.doctype.fieldname.options)"),
    ),
    doctype_from_enclosing_form=True,
    summary="Creates and appends a new row to a child table.",
)
```

Options-object properties (like `frappe.db.get_list(dt, { fields, filters })` or `frappe.call({ method, args })`) are declared using `object_prop`:

```python
JSArgSpec(ArgRole.FIELDS, pos=1, object_prop="fields"),
JSArgSpec(ArgRole.FILTERS, pos=1, object_prop="filters"),
```

`js_analyzer.py`, `semantic_tokens.py`, `diagnostics/rules/`, and `lsp_server.py` are all driven directly by `reg.js_methods`—no hardcoded callee checks are needed.

---

## 5. Managing `hooks.py` & Lifecycle Events

Edit `python/frappe_engine/registry/hooks.py`:

1. **Adding a `hooks.py` variable (`HookSpec`)**:
   ```python
   HookSpec(
       "extend_doctype_class",
       HookShape.DOCTYPE_CLASS_MAP,
       "Map DocType -> dotted Python mixin class(es) extending its controller class (Frappe v16+)",
       snippet='extend_doctype_class = {\n\t"$1": ["$0"]\n}',
       since="16",
   )
   ```
   - Set `tracked_by_evaluator=True` if `hooks_evaluator.evaluate_bench_hooks()` should evaluate and merge this hook across all apps in `sites/apps.txt` order.
   - Set `deprecation=DeprecationInfo(since="14", reason="...", replaced_by="jinja")` to mark a hook deprecated (provides metadata for `FR-HK-012`, hover deprecation notice, completion tag, and a reviewed replacement candidate where eligible).

2. **Adding lifecycle or scheduler events (`EventSpec`)**:
   - Document lifecycle events: `DOC_EVENT_CATALOG` (set `is_controller_lifecycle=True` if valid as a controller method on a `Document` subclass).
   - Scheduler frequencies: `SCHEDULER_EVENT_CATALOG`.
   - JS form lifecycle hooks: `JS_LIFECYCLE_EVENT_SPECS` in `js_apis.py`.

---

## 6. Managing Frappe Versions (Adding `prev` or `next` Versions)

### How Version Resolution Works

1. **Baseline Anchor**: `BASELINE_VERSION = 16` in `registry/versions/__init__.py` represents the baseline specs in `py_*.py`, `js_apis.py`, and `hooks.py`.
2. **Version Detection Precedence** (highest to lowest):
   1. `initializationOptions.frappeVersion` (or `frappe-vscode.frappeVersion` VS Code setting when not `"auto"`)
   2. `FRAPPE_VERSION` environment variable
   3. Auto-detected `apps/frappe/frappe/__init__.py` (`__version__`) → `pyproject.toml` → `sites/apps.json`
   4. Fallback to `BASELINE_VERSION` (`16`)
3. **Bidirectional Delta Chaining**:
   - `resolver.py` performs a BFS over `VERSION_DELTAS` starting from `BASELINE_VERSION` to find the shortest chain of `VersionDelta` hops:
     - **Backward (`prev`)**: e.g., `16 → 15 → 14`
     - **Forward (`next`)**: e.g., `16 → 17 → 18`
   - `"develop"` / `"latest"` resolves to the highest registered major version.
   - Versions outside `[min_supported, max_supported]` are clamped to the nearest boundary (`reg.clamped == True`), and the LSP logs an informational message in the Output channel.
   - To avoid false deprecation warnings when an older bench (e.g. v14) is clamped to a newer registry (e.g. v16), `DeprecationInfo.applies_to_version(actual_major)` automatically suppresses deprecation diagnostics, completion strikethrough tags, and hover deprecation notices whenever `actual_major < since`.
   - Resolved `VersionedRegistry` objects are immutable (`MappingProxyType` + frozen dataclass) and cached via `@lru_cache`.

### Step-by-Step: Adding a New Version (e.g., Frappe `v15` or `v17`)

1. **Create a delta file** under `python/frappe_engine/registry/versions/` (use `_template.py` as a starting point):
   - For a **previous** version (`v15`): create `versions/v15.py` with `from_version=16, to_version=15`.
   - For a **next** version (`v17`): create `versions/v17.py` with `from_version=16, to_version=17`.
   - For subsequent hops (`v18` after `v17`): create `versions/v18.py` with `from_version=17, to_version=18`.

2. **Declare additions, deletions, modifications, and deprecations** in `VersionDelta`:

   ```python
   # python/frappe_engine/registry/versions/v15.py
   from ..types import (
       MethodPatch,
       RemovalInfo,
       VersionDelta,
   )

   DELTA = VersionDelta(
       from_version=16,
       to_version=15,
       description="Frappe v16 baseline -> v15",
       # Remove v16-only Python methods (tombstone supplies evidence for FR-API-001 and reviewed replacement)
       py_methods_remove={
           "frappe.get_lazy_doc": RemovalInfo(
               introduced_in="16",
               reason="Lazy document loading was added in Frappe v16.",
               replaced_by="frappe.get_doc",
           ),
       },
       # Surgically patch existing methods without copying the full MethodSpec
       py_methods_modify={
           "frappe.get_all": MethodPatch(
               kwargs_remove=frozenset({"offset", "strict"}),
               deprecated_kwargs_remove=frozenset({"limit_start"}),
           ),
       },
       # Remove v16-only hooks & events
       hooks_remove={
           "extend_doctype_class": RemovalInfo(
               introduced_in="16",
               replaced_by="override_doctype_class",
           ),
       },
       doc_events_remove={
           "before_discard": RemovalInfo(introduced_in="16"),
           "on_discard": RemovalInfo(introduced_in="16"),
       },
   )
   ```

3. **Register the delta** in `python/frappe_engine/registry/versions/__init__.py`:

   ```python
   from .v15 import DELTA as V15_DELTA

   VERSION_DELTAS: tuple[VersionDelta, ...] = (
       V15_DELTA,
   )
   ```

4. **Test the new version**:
   - Verify `get_registry("15")` resolves with `resolved_major == 15` and `clamped == False`.
   - Add assertions in `python/tests/test_versioned_registry.py` covering completions, diagnostics (`FR-API-001`, `FR-API-002`, `FR-API-003`, `FR-HK-012`), and quick fixes for the new version.

### Patch & Tombstone Reference

| Type | Supported Incremental Operations |
| --- | --- |
| `MethodPatch` | `args_replace`, `args_add`, `args_remove_roles`, `args_remove_kwargs`, `kwargs_add`, `kwargs_remove`, `framework_kwargs_add`, `framework_kwargs_remove`, `deprecated_kwargs_add`, `deprecated_kwargs_remove`, `deprecation`, `since`, `summary`, `signature`, `return_type`, `completion_group`, `returns_doc`, `allows_dict_doc`, `n_plus_one_in_loop`, `require_whitelist`, `is_commit`, `track_call_sites` |
| `DocMethodPatch` | `args_replace`, `args_add`, `args_remove_roles`, `kwargs_add`, `kwargs_remove`, `deprecated_kwargs_add`, `deprecated_kwargs_remove`, `returns_doc`, `returns_child_doc`, `deprecation`, `since`, `summary`, `signature`, `return_type` |
| `JSMethodPatch` | `args_replace`, `args_add`, `args_remove_roles`, `scope`, `doctype_from_enclosing_form`, `doctype_from_dict_prop`, `supports_cdt_arg`, `require_whitelist`, `deprecation`, `since`, `summary`, `signature`, `track_call_sites` |
| `HookPatch` | `shape`, `description`, `tracked_by_evaluator`, `snippet`, `since`, `deprecation` |
| `EventPatch` | `description`, `is_controller_lifecycle`, `since`, `deprecation` |
| `RemovalInfo` | `removed_in` (forward removal) or `introduced_in` (backward removal), `reason`, `replaced_by` (reviewed replacement hint; not proof of eligibility) |

> [!TIP]
> To **un-deprecate** a method or hook in an older version (e.g., `jenv` wasn't deprecated yet or `limit_start` wasn't deprecated in v15), pass `deprecation=None` on the patch (or `deprecated_kwargs_remove=frozenset({"limit_start"})`). Omitting a field leaves it as `UNSET` (unchanged).

---

## 7. Registry-Driven Diagnostics & Quick Fixes

The shared validation service uses versioned registry declarations as semantic facts, not as automatic findings. Rule applicability, exact source role, availability, argument binding and coverage must be proved. The diagnostic runner owns findings; the action planner independently verifies a safe replacement and current source revision. A `replaced_by` hint alone does not authorize a fix.

| Registry fact | Current diagnostic | Action boundary |
|---|---|---|
| Confirmed API or hook unavailable | [FR-API-001](diagnostics/rules/api.md#fr-api-001) | Reviewed compatible API/hook replacement, only when proven |
| Available deprecated Python/JS API | [FR-API-002](diagnostics/rules/api.md#fr-api-002) | Reviewed compatible API replacement |
| Deprecated bound keyword | [FR-API-003](diagnostics/rules/api.md#fr-api-003) | Reviewed keyword rename when binding and equivalence hold |
| Available deprecated hook/event | [FR-HK-012](diagnostics/rules/hooks.md#fr-hk-012) | Reviewed compatible hook/key action only where eligible |
| Proven global `cur_frm` review | [FR-CR-008](diagnostics/rules/correctness.md#fr-cr-008) | Replacement requires a unique eligible receiver |
| Known scalar supplied as a table field | [FR-DT-007](diagnostics/rules/doctype.md#fr-dt-007) | No guessed table replacement |
| Incompatible Single read or write | [FR-DT-004](diagnostics/rules/doctype.md#fr-dt-004), [FR-DT-006](diagnostics/rules/doctype.md#fr-dt-006) | Only supported and equivalent Single transformations |

See the [canonical rule catalogue](../docs/diagnostics/README.md), [provider eligibility](diagnostics/quick-actions.md) and [configuration](diagnostics/configuration.md). There are no legacy diagnostic aliases or suppression IDs.

## 8. Testing & Coverage Maintenance

### Running Registry & Full Test Suites

```bash
# Fast registry-focused tests (version parsing, deltas, completions, hover, quick fixes, edge cases)
python -m unittest python/tests/test_versioned_registry.py -v

# Full Python suite
python -m unittest discover -s python/tests -p "test_*.py" -v
```

### Testing Custom Deltas in Isolation

Never mutate global `VERSION_DELTAS` in tests. Use `build_registry(..., deltas=...)` and `engine.set_registry_override(reg)`:

```python
from frappe_engine.diagnostics.models import SnippetInput, ValidationRequest
from frappe_engine.diagnostics.service import ValidationService

reg15 = build_registry(15, deltas=(my_v15_delta,))
engine.set_registry_override(reg15)
try:
    result = ValidationService(engine).validate(
        ValidationRequest(source=SnippetInput(text=code, language="python"))
    )
    diags = result.findings
finally:
    engine.set_registry_override(None)
```

### Method Coverage Tracker

Maintain exact versioned method declarations and independent coverage tests when changing the registry. The original complete supported-method inventory is unavailable; existing registry entries and tests do not establish exhaustive method coverage. Do not invent missing declarations or claim complete coverage until that inventory and actual supported-version evidence are recovered.

## Aliases, document receivers and editor hints

Define an alias on a Python, Document or JavaScript method with
`aliases=("another.public.name",)`. Each resolved name has its own entry.
The alias carries `alias_of` and a signature using its public name. Choose aliases
only for APIs with matching arguments, return values and behavior. For example,
`frappe.get_list` and `frappe.get_all` share their argument definitions. Each has
its own description because their permission handling differs.

Canonical version patches propagate to linked aliases by default. An explicit
alias patch overrides the inherited fields for that name. Set
`propagate_to_aliases=False` for a canonical-only change. Patches can add or
unlink aliases through `aliases_add` and `aliases_remove`.

Use a version
removal with `RemovalInfo` when the editor should explain why a name is
unavailable. Removing a canonical name leaves its surviving aliases independent. The shipped registry uses the v16 baseline with `v15.py` registered in `VERSION_DELTAS` (and `v17.py` present as an unregistered forward-hop scaffold). Tests can also inject synthetic major deltas.

The Python analyzer resolves a Document from a factory assignment, a
controller's `self`, or a uniquely bound document-event handler. Document-returning
methods preserve the receiver type. Child rows use the schema of the named
table, including in `append`, `extend`, `getone` and child-table loops.
A query-builder table exposes columns. A collection from `get_docs` supplies
Document receivers through iteration.

For a known receiver, `FR-DT-007` reports an error when a
proven table argument names a field of another type. `FR-DT-002` reports
proven missing parent or child fields. Runtime attributes and arbitrary onload keys
are accepted. Secondary DocTypes such as `parent_doctype` are validated
independently of the DocType that supplies fields and filters.

Signature help uses the active registry, bound DocType and cursor argument.
Hover over the invoked name for the signature, aliases and applicable version
notices. Hover over a bound field for its schema and customization information.
Python and JavaScript providers return an empty result for unrelated symbols.

## Related documentation

- [Diagnostics reference](diagnostics/README.md)
- [Developer guide](dev.md)
- [DocType diagnostics](diagnostics/rules/doctype.md)

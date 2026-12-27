# Code-quality diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

[Diagnostics reference](../README.md) · [Configuration and suppression](../configuration.md) · [API diagnostics](api.md) · [Performance diagnostics](performance.md)

These planned checks, including optional informational conventions, encode Frappe's upstream code-quality conventions, not general Python or JavaScript syntax errors. A convention review is not a runtime defect; see each canonical default. The six rules share the same parser and lexical binding analysis; they do not execute application code.

## Source basis

The upstream rule definitions were inspected in the supplied `semgrep-rules-develop` archive, identified by its ZIP comment as commit `81a6e3d47a328249e8ddf04c586e493dd5553002`. The corresponding [code_quality.yml](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/code_quality.yml) and [frappe_correctness.yml](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/frappe_correctness.yml) links identify the exact upstream files; the remote pinned pages could not be reopened, so the supplied archive is the verified basis for their contents. Framework-source references below identify version branches inspected on 13 December 2026, not every release or customized installation.

Examples are explanatory adaptations, not copied upstream fixtures or executed tests.

<a id="fr-ql-001"></a>
## Single args parameter (FR-QL-001)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional exact sole named args convention; exclude known framework/callable contract roles; never interpret *args/**kwargs as same.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `single-args` | PYTHON | all | any | any | `overusing-args` |

### Examples and limits

**Matching case:** Opt-in ordinary sole args parameter => info.

**Nonmatching or legitimate case:** Variadic or established interface binding excluded.

**Unknown context:** Unknown owner/parameter kind => partial when enabled.

**Additional verification examples:**

- Default off, explicitly enabled existing canonical override produces info. Higher scope overrides and scope gates unchanged. Prior cache identity invalidated on actual accepted effective policy or changed detector/registry contract; never reuse old findings under changed semantics.

### Quick actions and suppression

No signature rewrite. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/__init__.py` lines 1220–1231 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).
- `frappe-version-15/frappe/core/doctype/permission_inspector/permission_inspector.py` lines 60–67 (SHA-256 `62d10fe00ce3910f701547320d33454f1eab1052cfa78e16dc82fe7242c72191`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [code_quality.yml](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/code_quality.yml)

<a id="fr-ql-002"></a>
## Legacy in_list helper (FR-QL-002)

**Default:** Warning · enabled · configurable.

Prefer a native membership operation where the Frappe helper and native method have equivalent semantics. This avoids an unnecessary wrapper and makes the membership test explicit.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `in-list` | JAVASCRIPT | all | any | any | `use-vanilla-js-include` |

### Before and After — conditional native replacement

**What changes:** `in_list([1, 2], 2)` → **`[1, 2].includes(2)`** — use the native membership operation only after confirming equivalent behavior.

<details>
<summary>View original code</summary>

**Before**

```javascript
const found = in_list([1, 2], 2);
```

</details>

**After — proposed only after checking the installed helper**

```javascript
const found = [1, 2].includes(2);
```

The upstream `use-vanilla-js-include` rule in [code_quality.yml](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/code_quality.yml) explicitly proposes this substitution. The actual helper implementation for the target runtime was not independently located during this review. The example therefore demonstrates the upstream recommendation for an ordinary numeric array; it is conditional review guidance, not verified equivalence across Frappe versions. Verify the helper's comparison, missing-value and error behavior and the availability of native `includes` in the supported client before replacing it.

### Detection and exclusions

A verified Frappe global helper or proven stable alias, called ordinarily with exactly two non-spread expressions, matches. A known non-array receiver may still receive a warning. Local shadows, foreign imports, unrelated member methods, optional calls, constructors and other arities are excluded. An unresolved client environment or ambiguous binding produces incomplete coverage. Nested helper calls are independent findings.

The JavaScript profile is the approved JS source domain, not an additional TypeScript or arbitrary JSON domain.

**Quick action:** `frappe.fix.use-includes` is a reviewed edit, with no selection or Fix All. It requires fresh proof of ordinary array semantics, stable native method, equivalent comparison/evaluation order and safe source boundaries. Unknown receiver types, string receivers, custom `includes`, side effects and lost comments prevent an executable offer. Highlight the callee; suppress at the first call token.

<a id="fr-ql-003"></a>
## Redundant get_doc dict construction (FR-QL-003)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional existing exact unshadowed dict wrapper/verified get_doc kwargs shape; redundant style, not invalid.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `get-doc-dict` | PYTHON | all | any | any | `useless-get-doc-dict` |

### Examples and limits

**Matching case:** Opt-in literal keyword wrapper => info.

**Nonmatching or legitimate case:** Shadowed dict, unsupported mapping/overload or unrelated call excluded.

**Unknown context:** Unknown binding/overload => partial; action withheld.

### Quick actions and suppression

unwrap-get-doc-dict only verified identical keyword/evaluation/control semantics. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/core/doctype/doctype/doctype.py` lines 1904–1915 (SHA-256 `ad1a720c02719a9076ab7c80f45623d76a991e716257bcb825fd46379c2b0139`).
- `frappe-version-15/frappe/__init__.py` lines 1300–1317 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).
- `frappe-version-15/frappe/email/doctype/notification/test_notification.py` lines 136–142 (SHA-256 `d021ebbc5cd26a5dfe3b9418a1c59a2cab9df977a6bda3a0864ac49773c102ae`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [code_quality.yml](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/code_quality.yml)
- [Frappe Document API](https://docs.frappe.io/framework/user/en/api/document)
- [v15 document source](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/model/document.py)
- [v16 document source](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/model/document.py)

<a id="fr-ql-004"></a>
## Print in DocType source (FR-QL-004)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional structural print review in approved DocType scope with actual builtin binding; exempt known CLI/debug tooling purpose; no production leak inference from directory.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `doctype-print` | PYTHON | doctype-tree | any | any | `frappe-print-function-in-doctypes` |

### Examples and limits

**Matching case:** Opt-in actual builtin print in ordinary controller scope => review.

**Nonmatching or legitimate case:** Real data import CLI summary and shadowed print excluded.

**Unknown context:** Unknown output purpose => review only if binding proven, no leak claim.

### Quick actions and suppression

No universal logger/msgprint conversion. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/core/doctype/data_import/importer.py` lines 366–385 (SHA-256 `1df8d8c9d9ab9f507b22c121ebbd70c955fb788185213a0b81c6601497cb47e0`).
- `frappe-version-15/frappe/commands/utils.py` lines 170–184 (SHA-256 `ac317fec946c752d51bdb543676bfbbe430f54a5aae9bf80a71928a86839224f`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [frappe_correctness.yml](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/frappe_correctness.yml)
- [Frappe Logging API](https://docs.frappe.io/framework/user/en/api/logging)

<a id="fr-ql-005"></a>
## Functional map/filter usage (FR-QL-005)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional lexical builtin map/filter convention; preserve laziness and effects; do not claim incorrect or slow.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `map-filter` | PYTHON | all | any | any | `frappe-no-functional-code` |

### Examples and limits

**Matching case:** Opt-in actual builtin map/filter => info.

**Nonmatching or legitimate case:** Shadowed names and unrelated methods excluded; database map legitimate, style only.

**Unknown context:** Unknown binding => partial.

### Quick actions and suppression

No comprehension rewrite. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/database/database.py` lines 700–710 (SHA-256 `55c311cc48d7a76aa8ae025849c1b0054f9dc5ec7e6df6195fd165b0a9a9b5e9`).
- `erpnext-version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.py` lines 781–786 (SHA-256 `330e873cd1e596aa31e33bbc107f7ab0797ca6020499e8ac3fecb0abf1ca6f33`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [frappe_correctness.yml](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/frappe_correctness.yml)
- [Python tutorial on list comprehensions](https://docs.python.org/3/tutorial/datastructures.html#list-comprehensions)

<a id="fr-ql-006"></a>
## Query debugging argument (FR-QL-006)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional explicit debug true/1 in verified relevant query API; exclude proven debug tooling; no generic unrelated keyword finding. Do not infer unwanted output from argument alone.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `debug-argument` | PYTHON | all | any | any | `frappe-query-debug-statement` |

### Examples and limits

**Matching case:** Opt-in normal proven query debug=True => review.

**Nonmatching or legitimate case:** Permission Inspector deliberately uses debug; unrelated debug kw excluded.

**Unknown context:** Unknown API/default => partial or no action.

### Quick actions and suppression

remove-debug-argument only explicit intent, equivalent default and safe edit; no auto. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/core/doctype/permission_inspector/permission_inspector.py` lines 40–50 (SHA-256 `62d10fe00ce3910f701547320d33454f1eab1052cfa78e16dc82fe7242c72191`).
- `frappe-version-15/frappe/client.py` lines 81–94 (SHA-256 `60ea6683bbdf1ae9a9e1c6a8c6c3eaf4b68c8717dcc187e7caeff9b34a0b1cdb`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [frappe_correctness.yml](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/frappe_correctness.yml)
- [v15 Frappe API forwarding source](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/__init__.py)
- [v15 query implementation](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/model/db_query.py)
- [Database API](https://docs.frappe.io/framework/user/en/api/database)

## Configuration and suppression

All six rules use the [configuration and suppression guide](../configuration.md). Configure the canonical ID for enablement, severity and scoped suppression. Inline comments use the canonical ID or the exact upstream selector (or bare `nosemgrep` under its documented scope); the actual association is the proven token anchor described for each rule, not arbitrary nearby text. A suppression of one rule does not remove independent schema, API or security findings.

The reviewed-edit providers require current authorized source, validated evidence, explicit review and guarded application. No source action is offered from recovered proof or when transformation equivalence is unavailable. These are planned capabilities, not runtime-tested features.

Related: [DocType and field diagnostics](doctype.md), [API and callable diagnostics](api.md), [Performance diagnostics](performance.md), [Diagnostics reference](../README.md).

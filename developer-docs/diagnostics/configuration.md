# Configuration, severity and suppression

The extension uses `frappe-vscode.lsp.disabledApps` and `frappe-vscode.lsp.disabledAppsBySite` independently of the five diagnostic settings and app policy. See the [diagnostic reference](README.md) for the documentation status and the [developer guide](../dev.md) for the existing extension architecture. Examples illustrate configuration behavior; check version support before use.

**In this guide**

- [Configuration scopes](#configuration-scopes)
- [Policy precedence](#policy-precedence)
- [Rule defaults](#rule-defaults)
- [Scoped suppression](#scoped-suppression)
- [Inline suppression](#inline-suppression)
- [Applicability and coverage](#applicability-and-coverage)
- [Reading validation results](#reading-validation-results)
- [8. Rule applicability and upstream selectors](#8-rule-applicability-and-upstream-selectors)
- [9. Loading, trust and failure behavior](#9-loading-trust-and-failure-behavior)
- [10. Changes to policy](#10-changes-to-policy)
- [11. Configuration and suppression actions](#11-configuration-and-suppression-actions)
- [Related documentation](#related-documentation)
- [V15-informed policy examples](#v15-informed-policy-examples)


## Configuration scopes

Diagnostic policy controls which applicable rules are enabled, their presentation severity, and which findings are intentionally hidden. It does not grant filesystem access, determine site installation, change a rule's detection predicate, or disable shared metadata indexing, completions, navigation or semantic highlighting. The original LSP participation settings remain independent. An excluded source is not applicable after authorization; it is not a successfully validated clean file.

The policy belongs to the **app owning the analyzed source**, not the app defining a referenced DocType, hook or endpoint. For example, disabling ordinary findings for ERPNext does not remove ERPNext metadata needed when checking a custom app.

### VS Code settings

The five settings have window scope, with normal VS Code user/workspace resolution performed by the host first. There is no additional workspace-folder merge. All values are sent together as one trusted host snapshot, with the Python policy decoder authoritative.

| Full setting name | Value | Default |
|---|---|---|
| `frappe-vscode.diagnostics.enabled` | Boolean master gate for ordinary rules | `true` |
| `frappe-vscode.diagnostics.rules` | Map of configurable canonical rule IDs to rule overrides | `{}` |
| `frappe-vscode.diagnostics.suppressions` | Array of scoped suppression records | `[]` |
| `frappe-vscode.diagnostics.apps` | Exact app name → scope policy | `{}` |
| `frappe-vscode.diagnostics.sites` | Exact site name → scope policy with optional app map | `{}` |

For example, in workspace `settings.json`:

```json
{
  "frappe-vscode.diagnostics.enabled": true,
  "frappe-vscode.diagnostics.rules": {
    "FR-SEC-001": { "severity": "error" }
  },
  "frappe-vscode.diagnostics.suppressions": [],
  "frappe-vscode.diagnostics.apps": {
    "frappe": { "enabled": false },
    "erpnext": { "severityMap": { "error": "warning", "warning": "info" } },
    "my_app": {
      "suppressions": [
        {
          "paths": ["my_app/patches/**/*.py"],
          "rules": ["FR-TX-001"],
          "reason": "Intentional patch transaction boundary"
        }
      ]
    }
  },
  "frappe-vscode.diagnostics.sites": {
    "dev.localhost": { "rules": { "FR-QL-004": { "enabled": false } } },
    "prod.localhost": {
      "apps": {
        "my_app": { "rules": { "FR-QL-004": { "enabled": true, "severity": "error" } } }
      }
    }
  }
}
```

This keeps shared framework metadata accessible while disabling ordinary diagnostics in `frappe`, lowers the presentation severity for ERPNext in the indicated app layer, suppresses the selected transaction concern for a particular patch subtree, and demonstrates different site/app rules. Higher applicable layers may further override ordinary enablement or severity, as described below.

### Repository policy (shared team configuration)

The only repository policy file is `<authorized-app-root>/frappe-diagnostics.json`. It is located at the actual app checkout root, not in the nested Python package. For example, in `apps/my_app/frappe-diagnostics.json`:

```json
{
  "rules": { "FR-SEC-001": { "severity": "error" } },
  "suppressions": [
    {
      "paths": ["my_app/legacy/**/*.js"],
      "rules": ["FR-CR-008"],
      "reason": "Migration tracked by team"
    }
  ]
}
```

A source at `apps/my_app/my_app/legacy/form.js` has suppression path `my_app/legacy/form.js`. Team settings can be checked into that app's repository. Workspace settings can separately override the ordinary rule gates and severity for local development, but cannot cancel an inherited suppression. There is no nested directory cascade, alternate filename, `.semgrepignore` reader, reinterpretation of `.gitignore`, or executable configuration. The extension does not create a default policy file in every app.

### Schema reference

The same closed scope-policy schema is used by repository policy, workspace app entries, site entries and site-app entries. Only a site entry may contain `apps`; further nesting is invalid. Each property is optional; omission inherits the previous layer or contributes nothing.

| Property | Accepted value |
|---|---|
| `enabled` | Boolean scoped gate |
| `rules` | Object keyed by the 85 configurable canonical IDs. Each value has optional `enabled` (boolean) and `severity` (`error`, `warning`, `info`), with no other keys. |
| `severityMap` | Object keyed only by `error`, `warning`, `info`; values must be one of the same strings. Each mapping is applied once in its layer. |
| `suppressions` | Array of records with exactly `paths`, `rules`, `reason` (see [scoped suppression](#4-scoped-suppression)) |
| `apps` | Site entry only: exact app names mapped to scope policies without nested `apps`. |

There is no workspace-global `severityMap` setting. An empty map, empty suppression array or empty rule override is legal; an empty override has no effect. A suppression record must have nonempty paths and rules. Explicit overrides equal to the registry default are meaningful: they may reverse a lower layer, and must not be discarded as redundant.

App/site names are exact, case-sensitive discovered identities, not filesystem paths. A structurally valid name that is not yet discovered is an inert entry. Empty names, leading/trailing whitespace, slashes, backslashes, NUL/control characters, `.` or `..` and wildcard names are invalid. Ambiguous discovered app roots are not resolved by guessing. The active site is a trusted captured identity; text in source code does not select it.

Strict repository JSON and serialized host payloads reject unknown fields, duplicate object keys (including nested keys in JSON), invalid nesting, nulls, incorrect types or enum casing, boolean-as-integer values and noncanonical rule selectors. Repository JSON is strict UTF-8, without a BOM, comments, trailing commas, NaN, Infinity or executable references. No aliases, upstream IDs, wildcard/category IDs, branch-specific overrides or `off`/`hint` severity are accepted. `FR-SYS-001` may not appear as a configurable rule or suppression ID.

| Resource boundary | Maximum |
|---|---:|
| Saved repository policy | 256 KiB (262,144 bytes) |
| Serialized host policy | 2 MiB (2,097,152 bytes) |
| Suppression records per layer | 512 |
| Distinct paths per record | 128 |
| Distinct configurable IDs per record | 85 |
| Path pattern | 512 Unicode code points, 64 segments |
| Suppression reason | 512 Unicode code points |

These are the design bounds, not measured performance results. Nesting is limited to the schema. Oversized or invalid inputs are rejected rather than truncated. Runtime verification is required before release.

## Policy precedence

For an ordinary rule, resolve applicable layers from lowest to highest priority:

```mermaid
flowchart TD
    A[Canonical rule defaults] --> B[Workspace global rules and suppressions]
    B --> C[Owning app repository policy]
    C --> D[Workspace app policy]
    D --> E[Selected site policy]
    E --> F[Selected site and app policy]
    F --> G[Effective source policy]
```

Layers without a known applicable scope do not contribute; known absence is distinct from an unresolved scope. Site-wide policy excludes the nested `apps` map from its own layer. The global master gate is separate from the ordered scope layers.

### Enablement

Three independent gates control an ordinary rule:

- Global master: `enabled` is a hard gate. `false` cannot be overridden by any app, site or rule.
- Scope: begins `true`; the nearest explicit scope-level `enabled` across repository, workspace app, site and site-app replaces the preceding value. A site-app scope can re-enable an app for one site.
- Rule: begins at the canonical default; each explicit `rules[ID].enabled` replaces only that field.

The ordinary rule is enabled only if all three gates are true. A rule-level `true` does not defeat a false scope gate. In contrast, `FR-SYS-001` is mandatory, always `error` for eligible supported syntax sources, and immune to all ordinary disablement, severity maps and suppression. Authorization and source participation checks still occur first.

| Global master | App scope | Site-app scope | Rule | Ordinary enabled? |
|---|---|---|---|---|
| true | false | omitted | true | No |
| true | false | true | true | Yes |
| true | false | true | false | No |
| false | false | true | true | No |

All unshown layers in this example contribute no override. Disabling a rule is not the same as suppressing its already evaluated findings.

### Severity

Start from the canonical severity. At each applicable layer, map the incoming severity once using that layer's `severityMap`, then replace it with any explicit per-rule severity in that layer. Global severity changes use rule overrides only. A higher layer may remap a lower explicit override. Severity maps never disable a rule and do not chain within a layer. For example, `{"error":"warning","warning":"info"}` turns incoming `error` into `warning`, not `info`.

| Example for `FR-SEC-001` | Severity after layer |
|---|---|
| Default | warning |
| Global explicit error | error |
| Repository map error → warning | warning |
| Workspace app map warning → info | info |
| Site explicit error | error |
| Site-app map error → warning and explicit error | error |

Remove the final explicit rule override and the result is `warning`. Removing an override restores inherited behavior, not necessarily the registry default. The effective severity is canonical, shared by every surviving branch of the same rule; it never escalates because several matches contributed. The LSP mapping is error = 1, warning = 2, info = 3; there is no fallback severity for invalid data.

### Suppression inheritance

Suppression records are additive across all applicable layers. Any matching canonical suppression hides the entire canonical finding. An `enabled:true` override cannot undo an inherited suppression; edit the original defining layer to remove it. Global and site suppressions can match identical app-relative paths in multiple apps, so prefer narrower app or site-app policy for exceptions.

## Rule defaults

74 rules are enabled by default, including mandatory syntax; 12 ordinary rules are opt-in. The canonical default severity and configurability are documented with each rule, not repeated here. See the [diagnostic reference](README.md). The mandatory syntax diagnostic `FR-SYS-001` is always an error for eligible supported sources; ordinary policy cannot disable or suppress it.

<a id="4-scoped-suppression"></a>
## Scoped suppression

A record requires exactly three properties:

```json
{
  "paths": ["my_app/legacy/**/*.js", "my_app/compat.py"],
  "rules": ["FR-CR-008", "FR-QL-002"],
  "reason": "Legacy compatibility migration"
}
```

Both arrays must be nonempty, contain distinct normalized entries, and use only valid patterns/ordinary canonical IDs. Reason is nonblank after trimming, single-line, without controls and at most 512 Unicode code points. The reason is provenance for a human reviewer, not a semantic matching criterion. Within each array matching is OR; between path and rule it is AND. Any matching record hides that canonical finding. Upstream selectors are not accepted here.

### Root-relative pattern syntax

Paths are normalized using `/` and actual case-sensitive filename spelling. For owned sources the root is the owning app checkout, even in global/site suppression. For authorized, known-unowned sources it is the unique enclosing workspace root. Matching is anchored at that root, not a substring search, and never expands patterns on disk.

| Pattern token | Meaning |
|---|---|
| Literal segment | Exact segment |
| `*` | Zero or more characters within one segment |
| `?` | Exactly one Unicode code point within one segment |
| Whole segment `**` | Zero or more complete path segments |

| Pattern | Matches | Does not match |
|---|---|---|
| `patches/**/*.py` | `patches/a.py`, `patches/v1/a.py` | `other/patches/a.py` |
| `**/test_*.py` | `test_a.py`, `module/test_a.py` | `module/Test_a.py` |
| `legacy/**` | Known paths below `legacy` | `other/legacy/a.py` |
| `file?.js` | `file1.js` | `file12.js` |
| `**` | Every known relative path in the selected scope | Unknown path is not assumed to match |

Absolute paths, drive prefixes, empty segments, trailing slash, `.` and `..`, backslash escapes, embedded `**` such as `foo**bar`, regex, brackets, braces, negation and `~` are unsupported. A literal filename containing an unsupported character or glob metacharacter cannot be automatically encoded as an exact-file suppression. Pattern validation rejects unsupported inputs; it does not weaken a pattern to make it match.

### Snippets

Pathless snippets use global policy and a verified selected site, not an inferred app from a DocType name. Path-dependent suppression is unknown when the path is unavailable, including `**`.

If a configured suppression could affect a finding, withhold uncertain evidence and report partial coverage unless independent proven inline suppression removes all support. An authorized `context_path` supplies verified path and ownership for policy matching, but does not grant the snippet disk identity or edit authority. Unknown ownership/site identity for an actual source is not a known absence of an app/site layer; do not silently fall back to less specific policy.

## Inline suppression

Inline directives apply only to actual comment tokens from the selected parser or structured patch parser. Python and patch comments use `#`; JavaScript uses `//` or `/* ... */`. Strict JSON has no comments. Within an eligible decoded embedded JavaScript unit, only actual JS comments in that unit are recognized. Strings, template text, regular expressions, raw JSON text, opaque patch `execute:` payload text and parser error-node text are not comment tokens.

| Directive | Effect |
|---|---|
| `frappe-ignore: FR-SEC-001` | Suppress the complete matching canonical group, including native and upstream supports |
| `frappe-ignore: FR-SEC-001, FR-TX-001` | Suppress the listed canonical groups at their matching anchors |
| `nosemgrep: frappe-manual-commit` | Suppress only matching upstream branch support assigned that exact selector |
| `nosemgrep` | Suppress applicable upstream-backed evidence only, never unrelated native evidence |

Examples (a finding is suppressed only when its actual rule predicate and anchor match):

```python
# nosemgrep: frappe-manual-commit
frappe.db.commit()
frappe.db.sql(query)  # nosemgrep
frappe.get_doc('Customer', name)  # frappe-ignore: FR-PF-001
frappe.db.commit()  # Required operational boundary; nosemgrep: frappe-manual-commit
```

```javascript
// frappe-ignore: FR-CR-008
cur_frm.refresh();
frappe.msgprint('Welcome'); // nosemgrep: frappe-missing-translate-function-js
/* nosemgrep */
frappe.msgprint('Message');
```

A bare `nosemgrep` on a SQL match can remove upstream support without removing independently established native `FR-SEC-001` evidence. In contrast, `FR-CR-008` has a single merged upstream-backed branch; its exact `frappe-cur-frm-usage` selector can remove that support without any separate duplicate native branch.

### Directive grammar

Keywords and IDs are case-sensitive. After removing the actual comment delimiters, the supported grammar is:

```text
canonical-id  := FR-[A-Z]+-[0-9]{3}  (exact configurable registered ID)
upstream-id   := [A-Za-z0-9_-]+      (exact registered upstream selector)
selector-list := id (hws* ',' hws* id)*
upstream      := 'nosemgrep' (hws* ':' hws* selector-list)?
canonical     := 'frappe-ignore' hws* ':' hws* selector-list
hws           := space or tab
```

A directive starts at the beginning of the trimmed comment body or immediately after a literal semicolon or same-language comment marker in that body, with optional horizontal whitespace. The selector payload ends at a semicolon, explicit ` -- ` reason delimiter, or same-language comment marker. One directive per segment.

Balanced quoted illustrative code (single, double or backtick quotes) does not contribute delimiters or directives; an unterminated quoted example is not a valid segment. Bare `nosemgrep` requires empty remainder or an explicit reason delimiter/next directive. For a block comment, strip delimiters and conventional leading `*` from each physical line; only a single-line block or its final content line can carry a directive, associated with the closing line.

| Comment body | Interpretation |
|---|---|
| `maintenance; nosemgrep: frappe-manual-commit -- explained` | Valid exact selector with explanation |
| `frappe-ignore: FR-TX-001, FR-TX-001` | Duplicate valid selector deduplicated |
| `frappe-ignore: FR-TX-001, FR-UNKNOWN-999` | Known valid ID applies; unregistered syntactically valid ID does not |
| `frappe-ignore` | Invalid; no suppression |
| `nosemgrep:` | Invalid; no suppression |
| `nosemgrep: frappe-manual-commit,` | Invalid whole list |
| `frappe-ignore: fr-tx-001` | Invalid casing |
| `nosem` or wildcard/category/branch selector | Unsupported |
| `example: 'nosemgrep'` | Quoted illustration; no suppression |

Malformed whole-list grammar suppresses nothing. Unknown but syntactically valid selectors do not suppress; valid known selectors in the same syntactically valid list still apply. Optional tooling may report sanitized malformed/unknown-selector information; there is no additional diagnostic ID or coverage failure merely for malformed directives.

### Exact anchor and line association

Each evidence record has a semantic subject, primary display range and an explicit suppression anchor (`suppression_span`). The anchor is the actual match start, not necessarily the displayed diagnostic range.

For example, it may be a call expression start, a decorator or function start, the repeated key occurrence, or a hook registration/key according to the individual rule. See [diagnostic reference](README.md) for category links. A core source advisory anchors at the start of the file.

| Actual comment placement | Target line |
|---|---|
| Inline or trailing comment | Same line as the comment end |
| Block comment before code on its line | Same line |
| Standalone comment with only surrounding horizontal whitespace | Immediately following physical/logical line |
| Standalone comment followed by blank/comment line | That immediate line only, no skipping |
| Standalone comment at EOF | No target |
| Multiline block directive on final content line | Closing line if inline; next line if standalone |

For multiline constructs, a comment on the final line does not suppress an anchor on the first line unless a separate matching branch actually anchors on the final line. Matching never uses arbitrary span overlap, indentation, ranges or cross-file propagation. A first-line standalone comment targets the second line, not a start-of-file advisory at offset zero.

For canonical suppression, consider the subject start and the explicit anchors of every supporting record for the same finding key. A canonical directive at any accepted anchor removes all support for that group, not another occurrence with the same rule ID. For upstream suppression, check the evidence's own branch anchor and exact assigned selector set. Every selector in a branch's nonempty set must match; the current 50 assignments each have one selector.

Bare `nosemgrep` covers all upstream selectors only. See the complete [rule applicability and upstream selectors](#8-rule-applicability-and-upstream-selectors).

Coordinates are mapped using the captured `SourceMap`, not display columns or raw string scans. CRLF, Unicode and embedded strings use their verified mappings; decoded units have their own logical lines. A comment in one unit never suppresses another unit or host JSON. Ordinary suppression anchors are nonempty when a token/node exists, with zero length permitted only for defined source-level or EOF anchors.

Confirmed mandatory syntax may use a verified interior or EOF insertion boundary where subject, primary and suppression spans coincide; that exception does not permit ordinary interior zero-width anchors. Mandatory syntax bypasses suppression and offers review guidance only.

## Applicability and coverage

A rule is not a blanket search across all source files. Authorization, capture, supported language, path, source role and candidate-level metadata determine whether each branch can be evaluated. Policy does not read files or parse sources; it uses the captured context and shared facts described in [developer guide](../dev.md).

1. Authorize and capture the source. Denied reads are protected outcomes regardless of configuration. Unsupported or explicitly excluded sources are not applicable (unsupported snippet languages may be rejected); never report a clean result.
2. Reject proven domain mismatch as `NOT_APPLICABLE`. Verified Python hooks can participate in both `PYTHON` and `HOOKS`; JSON is `JSON` plus verified `EMBEDDED_JS` units, never ordinary `JAVASCRIPT`. Explicit patch snippets are `PATCHES` even without app ownership.
3. For compatible ordinary branches, apply the master/scope/rule gates before unknown role, path or version checks. Disabled branches are `DISABLED`, not incomplete because of facts they did not need. Mandatory syntax ignores ordinary gates. When ordinary policy is unavailable and the master is on, mark potentially applicable ordinary branches unavailable without running their detectors; proven domain/path/role exclusions still win.
4. Evaluate path and source role. A known exclusion in either dimension wins over uncertainty in the other. Missing required path or role gives `UNKNOWN_APPLICABILITY`. Prepared facts may establish no eligible unit (`NOT_APPLICABLE`) or incomplete facts (`PARTIAL`/`UNAVAILABLE`). Version metadata is candidate-specific, not a global gate.
5. Only selected branches run. Maintain one selection per branch in stable canonical ID/branch order. Preserve the distinction between selection, detector coverage, raw evidence and final findings.

The closed selection reasons are `domain_mismatch`, `master_disabled`, `scope_disabled`, `rule_disabled`, `path_excluded`, `path_not_included`, `path_unknown`, `role_mismatch`, `role_unknown`, `policy_unavailable`, `selected` (or no reason for selected). Provider-derived conditions use the existing `no_eligible_unit`, `version_unknown`, `version_unsupported`, `metadata_incomplete` issue/coverage contracts. Do not infer a new branch state from severity or suppression.

### Source path profiles

The applicability paths below differ from configurable suppression globs. They are fixed intrinsic branch filters. Normalize a verified path relative to the owning bench where known, otherwise its verified enclosing workspace/app root.

Use observed ancestor/suffix segments and actual app-root name as needed; do not invent missing parents or traverse above authorized roots for source access. If missing ancestry could change a decision, applicability is unknown. `all` needs no path; every non-`all` profile requires verified path context, including exclusion-only profiles. Match case-sensitively using normalized separators; authorization may separately case-fold platform identity.

No substring approximations.

| Profile | Include patterns (any) | Exclude patterns (any) | Deterministic match |
|---|---|---|---|
| all | — | — | true without path context |
| not-test | — | `**/test_*.py` | reject basename matching case-sensitive `test_*.py` |
| doctype-tree | `**/doctype/*` | — | require exact `doctype` ancestor segment and at least one descendant segment |
| not-patch-demo | — | `**/patches/**`, `**/demo/**` | reject exact `patches` or `demo` ancestor directory segment |
| test-or-helper | `**/test_*.py`, `**/frappe/tests/ui_test_helpers.py` | — | basename `test_*.py` OR suffix segments `frappe/tests/ui_test_helpers.py` |
| hooks-file | `hooks.py` | — | basename equals `hooks.py`; HOOKS domain additionally requires verified hook role |
| report-python | `**/report`, `report.py` | `**/regional`, `**/test_*` | exact `report` ancestor directory OR basename `report.py`; reject exact `regional` ancestor directory OR any segment starting `test_` |
| report-js | `**/report` | — | exact `report` ancestor directory |

Upstream filters are branch-local. For example, test-file exclusion does not remove native SQL checks, and patch/demo exclusion does not remove native lifecycle/event commit checks. `my_doctype`, `reports` and `test_a.py.bak` are not equivalent to the exact patterns. Use verified `context_path` for a snippet when path-dependent analysis is needed.

### Source roles

| Role | Verified condition and boundary |
|---|---|
| `any` | No extra role gate |
| `core-edit` | Actual source file under an indexed Frappe or ERPNext root, with at least one non-core custom app (excluding HRMS from that custom-app criterion); pathless snippets are not actual core edits; incomplete catalogue gives unknown/partial |
| `schema-json` | Recognized DocType, Custom Field or applicable Property Setter/fixture schema record; ordinary JSON not applicable; unresolved schema role is not clean |
| `controller-candidate` | Verified controller file/class metadata or candidate relation from Python facts; no guessed DocType from filename |
| `patch-module` | Actual Python patch module in verified app context; registration/ownership required for module resolution |
| `doctype-script` | Verified DocType-associated JS source with metadata for child-table placement |
| `hooks-file` | Actual or authorized snippet `hooks.py` context with supported Python hook role; ordinary Python is not automatically HOOKS |
| `patches-source` | Verified `patches.txt` or explicit patch snippet; structural syntax/duplicates do not require app ownership; target resolution does |
| `eligible-embedded-unit` | Approved mapped JSON expression/program unit; ordinary strings not code; absence of unit is not applicable, malformed supported expression may yield mandatory syntax and incomplete facts |

Domains are `PYTHON`, `JAVASCRIPT`, `JSON`, `HOOKS`, `PATCHES`, `EMBEDDED_JS`, and `SUPPORTED` (all supported roots, not bypassing authorization). Patch entry syntax belongs to ordinary `FR-PT-004`, not an additional mandatory syntax branch.

### Version profiles

| Profile | Candidate-level contract |
|---|---|
| `any` | No additional version-profile gate; exact semantic proof may still depend on actual metadata |
| `availability` | `FR-API-001`: recognized subject proven unavailable for actual target version |
| `deprecation` | `FR-API-002`, `FR-API-003`, `FR-HK-012`: available known subject whose deprecation is effective for actual version |
| `known-hook-registry` | `FR-HK-005`, `FR-HK-010`, `FR-HK-011`: proven unknown name distinguished from known unavailable or recognized custom hooks |

Capture configured/detected actual version and resolved registry identity. An explicit configured version override takes precedence over detection. Unknown version, auto without detection, develop without verified metadata, and unsupported/clamped registry do not prove absence or effective deprecation. An independently proven introduction/removal fact may still establish unavailability (e.g. actual numeric target below known introduction version).

Use metadata precision, not a guessed latest version. A version-dependent candidate that cannot be decided is partial/unavailable; no relevant candidates can still evaluate zero. Version-independent branches continue.

Known unavailable names belong to API-001, not unknown or deprecated hook checks; disabling API-001 does not change this semantic ownership. An active custom hook proven by discovery is not unknown simply because absent from the built-in registry. All supplied upstream branches are version-independent; global `cur_frm` checking has no v14 minimum or `deprecate_cur_frm` setting. Controller replacement policy is not gated to v16, though compatible replacement guidance may depend on version.

See the [API](rules/api.md), [hook](rules/hooks.md) and [correctness](rules/correctness.md) guides for the rule-specific conditions.

## Reading validation results

Suppression hides a supported occurrence, not a failed analysis. A result with no findings but incomplete coverage is not proof that the file is clean. Independently proven findings can remain visible even when some facts are unavailable. Policy never changes the rule's detection predicate. An upstream suppression removes only the corresponding upstream support; canonical suppression removes all support for the matching occurrence.

## 8. Rule applicability and upstream selectors

Each rule page lists its intrinsic source domains, path and role restrictions, version conditions and supported upstream selectors. Use canonical IDs for configuration; use assigned upstream selectors only in `nosemgrep`. A rule with several detection branches is still one configurable rule. See the [diagnostic reference](README.md).

## 9. Loading, trust and failure behavior

A repository policy is discovered once per authorized app root using existing ownership discovery, including authorized linked/external app roots. Only saved disk bytes participate. An unsaved editor buffer is not installed as team policy. Guarded reads require an authorized regular file, stable identity/content digest and coherent read; symlink/reparse leaves, root escapes and unauthorized reads are denied. Workspace trust alone is not source authorization.

Without policy trust, only an authorized existence check is permitted; confirmed absence can contribute no layer, but presence or uncertain absence makes ordinary policy unavailable.

| Situation | Expected policy behavior |
|---|---|
| Exact root file confirmed absent | No repository layer |
| Valid saved file | Install coherent policy for that owner |
| Invalid JSON/schema/oversized or unsafe policy | Invalid; quarantine ordinary diagnostics for the owner |
| Unreadable, unstable or unavailable policy | Unavailable; never infer absence |
| Saved repair or verified deletion | Re-evaluate affected owner; resume ordinary validation where eligible |
| Invalid initial host settings | Explicit invalid-policy state, not default/clean success |
| Invalid host update | Atomic rejection of invalid values; visible configuration issue and no implicit default/last-good fallback for the invalid desired context (see contract note below) |

Invalid/unavailable repository policy clears incompatible ordinary findings and action eligibility for that app; other apps continue. No previous disk-policy fallback. Mandatory syntax can still be evaluated and published when independently eligible. A known valid global hard gate of false disables ordinary work even if the owning app policy has an issue; the known configuration issue remains visible. Invalid repository schema is a configuration issue, not an additional diagnostic ID.

Regular strict JSON syntax validation of the editor text remains separate. Sanitize errors and telemetry: do not expose policy bodies, source text or protected paths.

An invalid update is rejected without partially installing its values. Invalid desired settings must not be represented as valid diagnostic coverage. Correct the configuration and wait for accepted synchronization before requesting an action; do not assume a silent rollback.

### Standalone MCP configuration

The target standalone host supports optional `--site` (verified selection) and `--diagnostics-settings` (absolute operator-selected path to a strict UTF-8 JSON file under explicit trusted startup roots). Unlike VS Code settings keys, this host file uses the exact five unprefixed keys:

```json
{
  "enabled": true,
  "rules": {},
  "suppressions": [],
  "apps": {},
  "sites": {}
}
```

The same schema and 2 MiB limit apply. Omission of the file uses explicit canonical defaults; omission of site uses verified existing engine scope, not an assumed editor site. A supplied invalid policy is explicit invalid-policy state, not fallback. The standalone host reads these settings at startup; changes require explicit process restart, whereas app-root policy follows the existing refresh path.

It does not automatically read `.vscode/settings.json`, interpolate environment variables, execute scripts or export settings/secrets. The MCP validation caller cannot inject trusted settings, site membership or authorization. Matching standalone and editor policy requires equivalent trusted context; it is not guaranteed merely because they use the same bench. See the [developer guide](../dev.md).

## 10. Changes to policy

Saved app policy and accepted workspace changes refresh only the affected diagnostic scope. A reason-only edit can invalidate a pending action without changing visible findings. An inactive site's policy does not by itself refresh the active site. Results and actions based on superseded policy must not remain current. Do not treat pending refresh as a clean workspace.

## 11. Configuration and suppression actions

These are the existing shared action identities, not new commands. All are separate from detector evidence and require the current surviving finding, validated schema and exact eligible selector, a coherent authorized capture and the required host capability. Seven ordinary providers cannot mutate mandatory syntax; `review-finding` can provide guidance for confirmed syntax. None of these eight participates in Fix All. Read-only or uncertain targets do not authorize fallback edits.

| Provider ID | User-facing effect and boundary |
|---|---|
| `suppress-occurrence` | Insert or safely merge a canonical `frappe-ignore` at the proven anchor in eligible Python/JS/patch source; no choice schema, no blanket upstream directive, no strict JSON/recovered-source edit |
| `suppress-file` | Append exact owner-relative literal path, one canonical ID and a user reason at explicitly chosen app/site-app/team scope; do not broaden unrepresentable filenames |
| `suppress-app` | Append `paths:["**"]`, one canonical ID and user reason to selected app scope, not site-wide/global |
| `disable-global-rule` | Workspace-global `rules[ID].enabled=false` only; not the master switch or user profile; withhold if higher layers keep selected effective rule enabled |
| `set-app-rule-severity` | Change only selected app/site-app/repository rule severity; no offer if effective severity is unchanged or shadowed |
| `reset-app-override` | Remove exactly selected rule override or whole local app/site-app entry, preview all local effects; preserve repository and other inherited layers; no implicit unsuppress |
| `open-app-config` | Navigate to the exact authorized existing app-root file (including invalid readable policy); confirmed absent file gives creation guidance, not automatic creation |
| `review-finding` | Sanitized rule-specific explanation and optional authorized navigation; no edit or execution |

Choose local workspace app/site-app policy or shared team repository policy explicitly where allowed. Do not silently choose a shared file. File/app suppression requires a valid user-provided reason and preview of actual effect, including inherited suppression and other affected sources. Severity action targets local workspace app by default unless an explicit alternative is selected. Resetting an override never removes unrelated or inherited data.

Global rule disable is not necessarily a hard gate: later per-rule `true` can override it, so the action is withheld if it does not achieve the intended effect.

The occurrence action uses exact safe comment placement and prospective syntax/policy validation; other same-line findings, ambiguous comments, backslash continuations, layout, stale/recovered proof or unsupported language can make an edit unavailable. User-authored directives still follow the same matching grammar independently of action availability. Strict JSON ordinary findings may be suppressed through explicit scoped configuration, never by inserting comments into JSON. Access errors, incomplete coverage and withheld evidence are not suppression targets.

## Related documentation

- [Diagnostic reference](README.md)
- [DocType and field diagnostics](rules/doctype.md)
- [Developer guide](../dev.md)
- [Version-aware registry](../registry.md)
- [Extension overview](../../README.md)

## V15-informed policy examples

74 enabled by default (including mandatory FR-SYS-001); 12 opt-in. One canonical severity per rule. All 85 ordinary rules remain configurable. No additional profile settings key. These examples are alternative manual configurations, never applied automatically. Existing inheritance, trusted snapshot, scope gates and suppression remain unchanged. The team preset does not restore disproven predicates; security review is not a vulnerability verdict. Unknown version or unavailable proof remains partial.

Opt-in IDs: `FR-SYS-002`, `FR-HK-010`, `FR-HK-015`, `FR-HK-016`, `FR-PT-003`, `FR-QL-001`, `FR-QL-003`, `FR-QL-004`, `FR-QL-005`, `FR-QL-006`, `FR-SEC-014`, `FR-TR-002`.

### Framework Default

<details>
<summary>Show the complete framework-default settings JSON</summary>

```json
{
  "frappe-vscode.diagnostics.rules": {
    "FR-SYS-002": {
      "enabled": false,
      "severity": "info"
    },
    "FR-DT-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-DT-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-DT-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-008": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-008": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-009": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-010": {
      "enabled": false,
      "severity": "info"
    },
    "FR-HK-011": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-012": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-013": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-014": {
      "enabled": true,
      "severity": "info"
    },
    "FR-HK-015": {
      "enabled": false,
      "severity": "warning"
    },
    "FR-HK-016": {
      "enabled": false,
      "severity": "info"
    },
    "FR-API-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-003": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-API-005": {
      "enabled": true,
      "severity": "error"
    },
    "FR-API-006": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-007": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TX-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-TX-003": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TX-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-PF-001": {
      "enabled": true,
      "severity": "info"
    },
    "FR-PT-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-PT-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-PT-003": {
      "enabled": false,
      "severity": "info"
    },
    "FR-PT-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-FX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-QL-001": {
      "enabled": false,
      "severity": "info"
    },
    "FR-QL-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-QL-003": {
      "enabled": false,
      "severity": "info"
    },
    "FR-QL-004": {
      "enabled": false,
      "severity": "info"
    },
    "FR-QL-005": {
      "enabled": false,
      "severity": "info"
    },
    "FR-QL-006": {
      "enabled": false,
      "severity": "info"
    },
    "FR-CR-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-005": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-008": {
      "enabled": true,
      "severity": "info"
    },
    "FR-CR-009": {
      "enabled": true,
      "severity": "info"
    },
    "FR-CR-010": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-011": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-012": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-002": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-003": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-SEC-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-006": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-SEC-008": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-009": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-010": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-011": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-012": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-013": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-014": {
      "enabled": false,
      "severity": "info"
    },
    "FR-SEC-015": {
      "enabled": true,
      "severity": "error"
    },
    "FR-TR-001": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-002": {
      "enabled": false,
      "severity": "info"
    },
    "FR-TR-003": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TR-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TR-006": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-007": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-RP-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-RP-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-UX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-UX-002": {
      "enabled": true,
      "severity": "warning"
    }
  }
}
```

</details>

### Team Style

<details>
<summary>Show the complete team-style settings JSON</summary>

```json
{
  "frappe-vscode.diagnostics.rules": {
    "FR-SYS-002": {
      "enabled": true,
      "severity": "info"
    },
    "FR-DT-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-DT-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-DT-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-008": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-008": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-009": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-010": {
      "enabled": true,
      "severity": "info"
    },
    "FR-HK-011": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-012": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-013": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-014": {
      "enabled": true,
      "severity": "info"
    },
    "FR-HK-015": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-016": {
      "enabled": true,
      "severity": "info"
    },
    "FR-API-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-003": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-API-005": {
      "enabled": true,
      "severity": "error"
    },
    "FR-API-006": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-007": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TX-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-TX-003": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TX-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-PF-001": {
      "enabled": true,
      "severity": "info"
    },
    "FR-PT-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-PT-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-PT-003": {
      "enabled": true,
      "severity": "info"
    },
    "FR-PT-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-FX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-QL-001": {
      "enabled": true,
      "severity": "info"
    },
    "FR-QL-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-QL-003": {
      "enabled": true,
      "severity": "info"
    },
    "FR-QL-004": {
      "enabled": true,
      "severity": "info"
    },
    "FR-QL-005": {
      "enabled": true,
      "severity": "info"
    },
    "FR-QL-006": {
      "enabled": true,
      "severity": "info"
    },
    "FR-CR-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-005": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-008": {
      "enabled": true,
      "severity": "info"
    },
    "FR-CR-009": {
      "enabled": true,
      "severity": "info"
    },
    "FR-CR-010": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-011": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-012": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-002": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-003": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-SEC-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-006": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-SEC-008": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-009": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-010": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-011": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-012": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-013": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-014": {
      "enabled": true,
      "severity": "info"
    },
    "FR-SEC-015": {
      "enabled": true,
      "severity": "error"
    },
    "FR-TR-001": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-002": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-003": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TR-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TR-006": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-007": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-RP-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-RP-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-UX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-UX-002": {
      "enabled": true,
      "severity": "warning"
    }
  }
}
```

</details>

### Security Review

<details>
<summary>Show the complete security-review settings JSON</summary>

```json
{
  "frappe-vscode.diagnostics.rules": {
    "FR-SYS-002": {
      "enabled": false,
      "severity": "info"
    },
    "FR-DT-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-DT-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-DT-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-DT-008": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-008": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-009": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-010": {
      "enabled": false,
      "severity": "info"
    },
    "FR-HK-011": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-012": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-HK-013": {
      "enabled": true,
      "severity": "error"
    },
    "FR-HK-014": {
      "enabled": true,
      "severity": "info"
    },
    "FR-HK-015": {
      "enabled": false,
      "severity": "warning"
    },
    "FR-HK-016": {
      "enabled": false,
      "severity": "info"
    },
    "FR-API-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-003": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-API-005": {
      "enabled": true,
      "severity": "error"
    },
    "FR-API-006": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-API-007": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TX-002": {
      "enabled": true,
      "severity": "error"
    },
    "FR-TX-003": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TX-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-PF-001": {
      "enabled": true,
      "severity": "info"
    },
    "FR-PT-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-PT-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-PT-003": {
      "enabled": false,
      "severity": "info"
    },
    "FR-PT-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-FX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-QL-001": {
      "enabled": false,
      "severity": "info"
    },
    "FR-QL-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-QL-003": {
      "enabled": false,
      "severity": "info"
    },
    "FR-QL-004": {
      "enabled": false,
      "severity": "info"
    },
    "FR-QL-005": {
      "enabled": false,
      "severity": "info"
    },
    "FR-QL-006": {
      "enabled": false,
      "severity": "info"
    },
    "FR-CR-001": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-003": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-005": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-006": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-CR-008": {
      "enabled": true,
      "severity": "info"
    },
    "FR-CR-009": {
      "enabled": true,
      "severity": "info"
    },
    "FR-CR-010": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-011": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-CR-012": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-003": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-004": {
      "enabled": true,
      "severity": "error"
    },
    "FR-SEC-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-006": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-007": {
      "enabled": true,
      "severity": "error"
    },
    "FR-SEC-008": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-009": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-010": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-011": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-012": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-013": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-SEC-014": {
      "enabled": false,
      "severity": "info"
    },
    "FR-SEC-015": {
      "enabled": true,
      "severity": "error"
    },
    "FR-TR-001": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-002": {
      "enabled": false,
      "severity": "info"
    },
    "FR-TR-003": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-004": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TR-005": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-TR-006": {
      "enabled": true,
      "severity": "info"
    },
    "FR-TR-007": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-RP-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-RP-002": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-UX-001": {
      "enabled": true,
      "severity": "warning"
    },
    "FR-UX-002": {
      "enabled": true,
      "severity": "warning"
    }
  }
}
```

</details>


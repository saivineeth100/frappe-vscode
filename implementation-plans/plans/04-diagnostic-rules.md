# Plan 04 — All 13 Diagnostic Rule Categories (`WP-R01`–`WP-R13`)

**Prerequisite:** Plan 03 (Tracks A & B) · **Components:** `C09`, `C07`, `C29` · **SLAs:** `SLA-2`, `SLA-3` · **Features:** `F035`, `F037` · **Parallelism:** **All 13 categories are independent (OCP) and can be implemented in parallel.**
**References (read before coding):** [Developer rule catalogue](../../developer-docs/diagnostics/README.md) · [VCP v15/v16 compatibility clauses](../../plans/tracking/current-vcp-clauses.csv) · [Upstream Semgrep-to-`FR-*` manifest](../../plans/tracking/upstream-fixture-manifest.csv) · [Golden test fixtures](../../plans/test-inputs/) · [Legacy detailed rule-branch notes](../../plans/plans/04-diagnostic-rules.md) *(note: `set_single_value` misuse is routed under `FR-DT-006` here per PoLA)*

---

## Shared OCP Rule-Module Contract (DRY — Defined Once)

Every category task below follows the identical clean pattern (never edit shared central lists when adding a category):
- **Authoritative rule spec (branches, false-positive guards, positive/negative/unknown cases, Frappe v15/v16 source citations):** Read `developer-docs/diagnostics/rules/<category>.md` (and `docs/diagnostics/rules/<category>.md`) before writing tests — this plan intentionally does not duplicate those 5,640 lines of per-branch specs.
- **Production module:** `python/frappe_engine/diagnostics/rules/<category>.py` exporting `RULES: tuple[RuleSpec, ...]` and pure detector functions accepting `(ValidationContext) -> Iterable[DiagnosticFinding]`. Zero direct SQLite, filesystem, or LSP imports.
- **Test module:** `python/tests/diagnostics/rules/test_<category>.py` + per-category fixture file `python/tests/diagnostics/fixtures/<category>.json` (plus read-only golden differential inputs from `plans/test-inputs/`).
- **Mandatory TDD Loop (per category):**
  1. **Red:** Author failing positive, negative (false-positive guard), edge-case, version-specific, and incomplete-coverage tests in `test_<category>.py` first.
  2. **Green:** Implement pure detectors consuming `ValidationContext` facts & lookup ports.
  3. **Refactor:** Extract shared helpers into `rules/_helpers.py` only when reused by ≥ 2 categories; run `pytest -q python/tests/diagnostics/rules/test_<category>.py` (< 1s).
- **Direct category spec links:** [doctype](../../developer-docs/diagnostics/rules/doctype.md) · [hooks](../../developer-docs/diagnostics/rules/hooks.md) · [api](../../developer-docs/diagnostics/rules/api.md) · [transactions](../../developer-docs/diagnostics/rules/transactions.md) · [performance](../../developer-docs/diagnostics/rules/performance.md) · [patches](../../developer-docs/diagnostics/rules/patches.md) · [fixtures](../../developer-docs/diagnostics/rules/fixtures.md) · [quality](../../developer-docs/diagnostics/rules/quality.md) · [correctness](../../developer-docs/diagnostics/rules/correctness.md) · [security](../../developer-docs/diagnostics/rules/security.md) · [translations](../../developer-docs/diagnostics/rules/translations.md) · [reports](../../developer-docs/diagnostics/rules/reports.md) · [ux](../../developer-docs/diagnostics/rules/ux.md).

---

## Complete Rule Catalog (84 Rules + 2 System Rules in Plan 03 = 86 Total)

### `WP-R01` — DocTypes & Fields (`rules/doctype.py` — 7 rules)
| Code | Summary | Default | Notes & PoLA Fix |
|---|---|---|---|
| `FR-DT-001` | Unknown DocType | Error · On | Qualified API/form slots only; ignore arbitrary strings. |
| `FR-DT-002` | Unknown field | Error · On | Owner-aware (parent vs child row vs linked DocType); respects Custom Fields & standard fields. |
| `FR-DT-003` | Invalid field relationship | Error · On | Invalid `Link`, `Table`, `Table MultiSelect`, `Dynamic Link`, or `fetch_from` target/path in DocType JSON. |
| `FR-DT-004` | Incompatible Single DocType read | Warning · On | Read-only misuse (e.g. regular read API incompatible with Single DocType in target version, or Single-only read API on regular DocType). |
| `FR-DT-005` | Submit hook on a non-submittable DocType | Warning · On | `on_submit`/`on_cancel`/`before_submit`/`before_cancel` on DocType with `is_submittable == 0`. |
| `FR-DT-006` | Incompatible Single DocType write | Error · On | **PoLA fix:** Covers BOTH regular write APIs misused on Single DocTypes AND Single-only write APIs (`frappe.db.set_single_value`) misused on regular DocTypes. |
| `FR-DT-007` | Non-table field used as table | Error · On | Scalar/layout field passed to child-table roles (`doc.append`, `frm.add_child`, etc.). |

### `WP-R02` — Hooks & Controllers (`rules/hooks.py` — 16 rules · Feature `F035`)
| Code | Summary | Default |
|---|---|---|
| `FR-HK-001` | Unresolved hook target | Error · On |
| `FR-HK-002` | Permission query handler signature (`permission_query_conditions`) | Error · On |
| `FR-HK-003` | Permission handler signature (`has_permission`) | Error · On |
| `FR-HK-004` | Document event handler signature (`doc_events`) | Error · On |
| `FR-HK-005` | Unknown document event | Warning · On |
| `FR-HK-006` | Website or social hook signature | Error · On |
| `FR-HK-007` | Wrong override or mixin target (`override_doctype_class`, `extend_doctype_class`) | Error · On |
| `FR-HK-008` | Conflicting app overrides across installed apps | Warning · On |
| `FR-HK-009` | `override_whitelisted_methods` target is not whitelisted | Error · On |
| `FR-HK-010` | Unrecognized hook name review | Info · Opt-in |
| `FR-HK-011` | Unknown scheduler event frequency/cron | Error · On |
| `FR-HK-012` | Deprecated hook or event (registry-driven) | Warning · On |
| `FR-HK-013` | Missing hook asset path in owning app | Error · On |
| `FR-HK-014` | Dynamic/opaque hook expression could not be checked | Info · On |
| `FR-HK-015` | Controller replacement policy review (`override_doctype_class` vs `extend_doctype_class`) | Warning · Opt-in |
| `FR-HK-016` | Controller lifecycle method naming review | Info · Opt-in |

### `WP-R03` — APIs & Callable Targets (`rules/api.py` — 7 rules)
| Code | Summary | Default |
|---|---|---|
| `FR-API-001` | API or hook unavailable in target Frappe version (registry tombstones) | Warning · On |
| `FR-API-002` | Deprecated Python/JS API (registry-driven) | Warning · On |
| `FR-API-003` | Deprecated keyword argument (registry-driven) | Warning · On |
| `FR-API-004` | Invalid background job target (`frappe.enqueue`) | Error · On |
| `FR-API-005` | Invalid client request endpoint (`frappe.call`/`xcall`/`frm.call`, missing/non-whitelisted) | Error · On |
| `FR-API-006` | Invalid Python callable target | Warning · On |
| `FR-API-007` | Missing required call arguments | Warning · On |

### `WP-R04` — Transactions & Background Jobs (`rules/transactions.py` — 4 rules)
| Code | Summary | Default |
|---|---|---|
| `FR-TX-001` | Manual `frappe.db.commit()` inside framework-owned transaction (controllers/hooks/whitelisted requests) | Warning · On |
| `FR-TX-002` | Post-save `self.<field>` mutations in `on_update`/`after_insert` not persisted | Error · On |
| `FR-TX-003` | Background job (`frappe.enqueue`) enqueued without `enqueue_after_commit=True` inside transaction | Info · On |
| `FR-TX-004` | External side effects (HTTP/email/realtime) inside uncommitted transaction hooks | Warning · On |

### `WP-R05` — Performance (`rules/performance.py` — 1 rule)
| Code | Summary | Default |
|---|---|---|
| `FR-PF-001` | Repeated DB/document query inside a loop (N+1 pattern, registry `n_plus_one_in_loop`) | Info · On |

### `WP-R06` — Patches (`rules/patches.py` — 4 rules · Feature `F037`)
| Code | Summary | Default |
|---|---|---|
| `FR-PT-001` | Invalid registered patch (missing module or missing top-level `execute()`) | Error · On |
| `FR-PT-002` | Duplicate patch registration in `patches.txt` | Warning · On |
| `FR-PT-003` | Possible unregistered patch module under `patches/` | Info · Opt-in |
| `FR-PT-004` | Invalid patch entry or section header syntax | Error · On |

### `WP-R07` — Fixtures (`rules/fixtures.py` — 1 rule)
| Code | Summary | Default |
|---|---|---|
| `FR-FX-001` | Broad unfiltered fixture export in `hooks.py` | Warning · On |

### `WP-R08` — Coding Style & Quality (`rules/quality.py` — 6 rules)
| Code | Summary | Default |
|---|---|---|
| `FR-QL-001` | Single parameter named `args` | Info · Opt-in |
| `FR-QL-002` | Legacy JS `in_list()` helper instead of `.includes()` | Warning · On |
| `FR-QL-003` | Redundant `frappe.get_doc({"doctype": ...})` wrapper | Info · Opt-in |
| `FR-QL-004` | `print()` statement review | Info · Opt-in |
| `FR-QL-005` | `map()` / `filter()` coding style review | Info · Opt-in |
| `FR-QL-006` | `debug=True` query argument left in code | Info · Opt-in |

### `WP-R09` — Frappe Correctness (`rules/correctness.py` — 12 rules)
| Code | Summary | Default |
|---|---|---|
| `FR-CR-001` | Site-specific state evaluated at module import time | Error · On |
| `FR-CR-002` | Raw cache access review (non-site-scoped Redis methods) | Warning · On |
| `FR-CR-003` | Child table mutated while iterating over it | Error · On |
| `FR-CR-004` | Duplicate literal dictionary key (Python/JSON) | Error · On |
| `FR-CR-005` | Global Redis flush (`flushall`/`flushdb`) | Error · On |
| `FR-CR-006` | Overwriting a Frappe `LocalProxy` | Error · On |
| `FR-CR-007` | Query `orderby` positional vs keyword compatibility | Error · On |
| `FR-CR-008` | Deprecated global `cur_frm` usage in JS | Info · On |
| `FR-CR-009` | Debounce created inside handler/render lifetime review | Info · On |
| `FR-CR-010` | Runtime monkey patch review | Warning · On |
| `FR-CR-011` | Mutating a cached document from `frappe.get_cached_doc` | Warning · On |
| `FR-CR-012` | Child table form script placed in standalone child JS file | Warning · On |

### `WP-R10` — Security Reviews (`rules/security.py` — 15 rules)
| Code | Summary | Default |
|---|---|---|
| `FR-SEC-001` | SQL string interpolation / formatting in `frappe.db.sql` | Warning · On |
| `FR-SEC-002` | Guest-accessible endpoint (`allow_guest=True`) review | Info · On |
| `FR-SEC-003` | Broad destructive database operation (`delete`/`truncate` without filters) | Warning · On |
| `FR-SEC-004` | Ignored permission check (`frappe.has_permission` return value unused & `throw` not set) | Error · On |
| `FR-SEC-005` | Permission bypass (`ignore_permissions=True` / `get_all`) inside whitelisted endpoint | Warning · On |
| `FR-SEC-006` | Site-wide `frappe.publish_realtime` without user/doctype/room scope | Warning · On |
| `FR-SEC-007` | Unprotected test endpoint decorated with `@frappe.whitelist()` | Error · On |
| `FR-SEC-008` | Broad `All`-role permission grant review in DocType JSON | Warning · On |
| `FR-SEC-009` | Session identity switching (`frappe.set_user`) review | Info · On |
| `FR-SEC-010` | Direct filesystem access review | Info · On |
| `FR-SEC-011` | Exception formatting / leakage review | Info · On |
| `FR-SEC-012` | Dynamic code execution (`eval`/`exec`/`frappe.safe_eval`) review | Info · On |
| `FR-SEC-013` | Unsafe template rendering (`render_template` / `mark_safe`) review | Info · On |
| `FR-SEC-014` | Missing parameter type annotations on whitelisted endpoint | Info · Opt-in |
| `FR-SEC-015` | State-mutating side effects inside GET-allowed whitelisted endpoint | Error · On |

### `WP-R11` — Translations (`rules/translations.py` — 7 rules)
| Code | Summary | Default |
|---|---|---|
| `FR-TR-001` | Empty translation key `_("")` / `__("")` | Info · On |
| `FR-TR-002` | Placeholder-only translation key | Info · Opt-in |
| `FR-TR-003` | Leading/trailing boundary whitespace inside translation key | Info · On |
| `FR-TR-004` | Python formatting (f-string/`.format`/`%`) evaluated before `_()` | Warning · On |
| `FR-TR-005` | JS template/concat formatting evaluated before `__()` | Warning · On |
| `FR-TR-006` | Split translation string concatenation review | Info · On |
| `FR-TR-007` | Untranslated raw field label interpolated in translated message | Warning · On |

### `WP-R12` — Reports (`rules/reports.py` — 2 rules)
| Code | Summary | Default |
|---|---|---|
| `FR-RP-001` | Untranslated report column/filter label | Warning · On |
| `FR-RP-002` | Translated strings used as business option values | Warning · On |

### `WP-R13` — User-Facing Messages (`rules/ux.py` — 2 rules)
| Code | Summary | Default |
|---|---|---|
| `FR-UX-001` | Untranslated user-facing message (`frappe.throw`, `frappe.msgprint`, `frappe.show_alert`) | Warning · On |
| `FR-UX-002` | Untranslated `frm.add_custom_button` label or group | Warning · On |

---

## Plan 04 Exit Gate

- All **86 rules** (74 On + 12 Opt-in across 14 categories) registered via OCP auto-discovery with zero duplicate IDs.
- All 13 per-category unit suites pass in < 2s total, plus golden fixture verification against `plans/test-inputs/fixture-*.json`.
- Zero I/O imports inside `diagnostics/rules/*.py`.

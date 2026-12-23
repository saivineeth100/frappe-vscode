# Plan 05 — Prospective Proof & All 55 Quick Actions (`F017`, `F049`–`F061`)

**Prerequisite:** Plan 04 · **Components:** `C08`, `C10`, `C11` · **SLAs:** `SLA-2`, `SLA-3`, `SLA-5` · **Features:** `F017` (prospective proof), `F049`–`F061`
**References (read before coding):** [All 55 quick-action eligibility & safety specs](../../developer-docs/diagnostics/quick-actions.md) · [User quick-action guide](../../docs/diagnostics/quick-actions.md) · [Validation & prospective overlay rules](../../developer-docs/diagnostics/validation.md) · [Native `CodeAction`/`WorkspaceEdit` flow](../../developer-docs/protocols.md#native-diagnostic-action-flow) · [Legacy per-action recipes](../../plans/plans/05-prospective-and-actions.md) *(superseded by native `WorkspaceEdit` + `needsConfirmation` transport where they differ)*

Implement private prospective validation overlays (`WP-04-B`) and all **55 `frappe.fix.*` quick-action planners (`WP-05`)** outputting standard VS Code `WorkspaceEdit` plans (with `ChangeAnnotation.needsConfirmation = true` for multi-file or risky edits) or confirmed command descriptors — working out of the box with zero `false`-by-default capability flags.

---

## Task 05.1 — `WP-04-B`: Private Prospective Overlay Proof (`C08` / `C10`)

**Files:** `python/frappe_engine/diagnostics/prospective.py`, `python/tests/diagnostics/test_prospective.py`

**Behavior & Invariants:**
- Given a candidate `WorkspaceEdit` (up to 8 target files, ≤ 2 MiB each), build a **private, request-local `CandidateOverlay`** that shadows committed SQLite rows without mutating SQLite or active editor buffers.
- Re-run `ValidationService` on the modified targets plus up to 64 affected dependent files (≤ 8 MiB closure via `SqliteDependencyStore` reverse lookups) within a 3s cooperative timeout.
- Confirm the proposed edit eliminates the target finding without introducing new syntax errors (`FR-SYS-001`) or unintended diagnostic regressions; if proof is inconclusive or exceeds bounds, mark the edit `needsConfirmation = true` or decline cleanly.

**TDD Cycle:**
1. **Red:** Write `test_prospective.py` covering clean local fix proof, regression rejection (fix introduces syntax error or breaks dependent file), private isolation (SQLite & active buffers untouched), and closure bound handling.
2. **Green:** Implement `prospective.py`.
3. **Refactor:** Ensure overlay memory releases deterministically on context exit.

---

## Task 05.2 — `WP-05`: Quick-Action Planner Core & Manual Fix All (`C10`)

**Files:** `python/frappe_engine/diagnostics/fixes/{__init__,edits,planner,registry}.py`, `python/tests/diagnostics/test_fix_planner.py`

**KISS / PoLA Redesign:**
- `FixPlanner` maps surviving `DiagnosticFinding` evidence → standard `ActionPlan`:
  - `kind="edit"` → standard `WorkspaceEdit` (exact UTF-16 ranges + `OptionalVersionedTextDocumentIdentifier` + `needsConfirmation: bool` flag).
  - `kind="command"` → structured command descriptor (`frappe-vscode.applyDiagnosticAction`) for host commands (`install-app`, `open-app-config`, `review-finding`).
- **Manual Fix All (`frappe-vscode.fixAllDiagnostics`):** Active document only, restricted to the 3 certified behavior-preserving local actions (`frappe.fix.replace-compatible-api`, `frappe.fix.replace-compatible-hook`, `frappe.fix.rename-keyword`), skipping overlapping edits and verifying via `prospective.py` before returning one atomic undoable `WorkspaceEdit`.

**TDD Cycle:**
1. **Red:** Write `test_fix_planner.py` testing non-overlapping edit composition, `needsConfirmation` classification, stale-version rejection, and manual Fix All strict 3-action whitelist.
2. **Green:** Implement `edits.py`, `planner.py`, and `registry.py` (OCP per-module provider registration).
3. **Refactor:** Ensure zero direct disk/subprocess execution anywhere in `diagnostics/fixes/`.

---

## Task 05.3 — `WP-05`: All 55 Quick-Action Providers (`F049`–`F061`)

**Files:** `python/frappe_engine/diagnostics/fixes/{local_code,schema_and_hooks,security_and_tx,translations_and_ux,cross_file,policy_and_guidance}.py`, `python/tests/diagnostics/test_fix_{local,cross_file,policy}.py`

### Complete 55-Action Inventory (Grouped by Cohesive Module)

1. **DocType & Schema (`schema_and_hooks.py` — 9 actions):**
   - `frappe.fix.replace-doctype` (`FR-DT-001`, `F049`) · `frappe.fix.replace-field` (`FR-DT-002`, `FR-DT-007`, `F050`) · `frappe.fix.replace-schema-reference` (`FR-DT-003`) · `frappe.fix.single-read` (`FR-DT-004`, `F052`) · `frappe.fix.single-write` (`FR-DT-006`, `F052`) · `frappe.fix.replace-hook-target` (`FR-HK-001`, `FR-HK-007`) · `frappe.fix.replace-hook-key` (`FR-HK-005`, `FR-HK-010`, `FR-HK-011`, `F054`) · `frappe.fix.replace-asset` (`FR-HK-013`) · `frappe.fix.replace-compatible-hook` (`FR-API-001`, `FR-HK-012` — *Fix All eligible*).
2. **APIs, Quality & Correctness (`local_code.py` — 14 actions):**
   - `frappe.fix.replace-compatible-api` (`FR-API-001`, `FR-API-002` — *Fix All eligible*) · `frappe.fix.rename-keyword` (`FR-API-003` — *Fix All eligible*) · `frappe.fix.replace-call-target` (`FR-API-004/005/006`) · `frappe.fix.supply-required-arguments` (`FR-API-007`) · `frappe.fix.add-fixture-filter` (`FR-FX-001`) · `frappe.fix.use-includes` (`FR-QL-002`) · `frappe.fix.unwrap-get-doc-dict` (`FR-QL-003`) · `frappe.fix.remove-debug-argument` (`FR-QL-006`) · `frappe.fix.replace-cache-method` (`FR-CR-002`) · `frappe.fix.remove-duplicate-key` (`FR-CR-004`) · `frappe.fix.use-local-proxy` (`FR-CR-006`) · `frappe.fix.keyword-orderby` (`FR-CR-007`) · `frappe.fix.replace-cur-frm` (`FR-CR-008`) · `frappe.fix.use-fresh-document` (`FR-CR-011`).
3. **Transactions & Security (`security_and_tx.py` — 10 actions, all `needsConfirmation=True`):**
   - `frappe.fix.remove-manual-commit` (`FR-TX-001`) · `frappe.fix.enqueue-after-commit` (`FR-TX-003`) · `frappe.fix.parameterize-sql` (`FR-SEC-001`, `F057`) · `frappe.fix.add-rate-limiter` (`FR-SEC-002`, `F058`) · `frappe.fix.enforce-permission-throw` (`FR-SEC-004`) · `frappe.fix.scope-realtime-event` (`FR-SEC-006`) · `frappe.fix.use-test-whitelist` (`FR-SEC-007`) · `frappe.fix.stringify-exception` (`FR-SEC-011`) · `frappe.fix.annotate-endpoint-parameter` (`FR-SEC-014`) · `frappe.fix.restrict-http-methods` (`FR-SEC-015`).
4. **Translations, Reports & UX (`translations_and_ux.py` — 10 actions):**
   - `frappe.fix.remove-empty-translation` (`FR-TR-001`) · `frappe.fix.remove-placeholder-wrapper` (`FR-TR-002`) · `frappe.fix.extract-translation-whitespace` (`FR-TR-003`) · `frappe.fix.format-python-after-translation` (`FR-TR-004`, `F059`) · `frappe.fix.format-js-after-translation` (`FR-TR-005`, `F059`) · `frappe.fix.merge-translation-literal` (`FR-TR-006`) · `frappe.fix.wrap-label-translation` (`FR-TR-007`) · `frappe.fix.wrap-report-label` (`FR-RP-001`) · `frappe.fix.separate-report-option` (`FR-RP-002`) · `frappe.fix.wrap-user-message` (`FR-UX-001`, `FR-UX-002`, `F060`).
5. **Cross-File Patch & Environment (`cross_file.py` — 4 actions, `needsConfirmation=True`):**
   - `frappe.fix.scaffold-patch` (`FR-PT-001`, `F061`, reuses `C28` patch planner) · `frappe.fix.register-patch` (`FR-PT-003`) · `frappe.fix.correct-patch-section` (`FR-PT-004`) · `frappe.fix.install-app` (`FR-DT-001`, `F051`, Tier-2 confirmed command).
6. **Settings, Suppression & Guidance (`policy_and_guidance.py` — 8 actions):**
   - `frappe.fix.suppress-occurrence` · `frappe.fix.suppress-file` · `frappe.fix.suppress-app` · `frappe.fix.disable-global-rule` · `frappe.fix.set-app-rule-severity` · `frappe.fix.reset-app-override` · `frappe.fix.open-app-config` · `frappe.fix.review-finding` (also covers review-only guidance for `F053`, `F055`, `F056`).

**TDD Cycle:**
1. **Red:** Author failing unit tests per action group verifying exact edit text/ranges, ineligible-case refusal (never guessing replacements), `needsConfirmation` flags, and prospective overlay re-validation.
2. **Green:** Implement all 6 cohesive provider modules.
3. **Refactor:** Verify 55/55 registered IDs match `docs/diagnostics/quick-actions.md` and `developer-docs/diagnostics/quick-actions.md`.

---

## Plan 05 Exit Gate

- All 55 `frappe.fix.*` actions registered, unit-tested, and prospectively verified in < 2s.
- Zero `false`-by-default capability flags; safe edits produce native `WorkspaceEdit`, risky/cross-file edits set `needsConfirmation=True`, and environment commands route cleanly through `C16`.

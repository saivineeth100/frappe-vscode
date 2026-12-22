# Plan 10 — Documentation closure, packaging and final verification

**Storage invariant:** Use the SQLite-backed capture/query design in Plan 03 after WP-04-A; no resident workspace mirror or legacy fallback.


<!-- task D-DOMAIN -->

## 89 — D-DOMAIN: Domain documentation completion

Prerequisite: I-F078. Components: DOC.  Resource budgets: see governing contract.

### Qualification requirements

**Visual and documentation evidence (RA-16/20).** Existing reconstructed text wireframes and approved interaction/state, keyboard, accessibility, high contrast, authorization and lifecycle contracts are the operative design reference. The current 75-page human-readable documentation package is available. Earlier original rendered mockup files remain unavailable. Do not assert pixel-identical fidelity, recreate a replacement historical artifact, or silently overwrite unavailable docs. If exact original visual fidelity is required, obtain those owner-supplied files with provenance/digest and separately reconcile; otherwise obtain actual native host layout/accessibility/state review against the included wireframes in the owning feature and final documentation review. Preserve exact active destinations and no duplicate retired pages. Verify actual installed behavior against the supplied existing documentation and reconstructed wireframes.


### Required tests

**Task:** D-DOMAIN. 0 local planned node bindings (counts include parent oracle verifiers and scoped witnesses, not independent executed cases). This is a receipt/review gate, not authorization to create test source. Use exact existing owner results, actual pinned environment and source/lock/artifact identity; no new test count or simulated PASS.


### RINT-01 — UI/transport documentation verification
Verify actual installed Dashboard command, native Explorer, one Inspector five tabs, later-owned graph/live integration and native .frappenb registration; document explicit unavailable/denied/stale states and no live fetch on open. User docs must not claim qualification from mock fixtures. Reconcile the existing supplied user pages in place. Use actual RINT registration and integration receipts; original visual wireframes remain unchanged.

### SIDX-01 — user documentation behavior

Existing Bench/app view, Editor, Inspector and graph preserve user operations. Explain lazy expansion, full authorized server-side search with explicit incomplete/stale state, no automatic live-site acquisition; do not imply UI mockups or unsupported performance verified. Update actual supplied docs in place, no regenerating all pages.

Verify the delivered domain user/developer guides against the actual qualified feature behavior. Verify one documentation page/topic at a time; update examples and version/permission limitations only when actual behavior differs. Do not regenerate existing documents or create unadmitted destinations. No demo GIF requirement in the reader-facing deliverable.

Exact documentation destinations (each requires separately admitted page/topic): `developer-docs/ai.md`, `developer-docs/architecture.md`, `developer-docs/bench-and-explorer.md`, `developer-docs/editor-intelligence.md`, `developer-docs/live-site-workbench.md`, `developer-docs/protocols.md`, `developer-docs/security.md`, `developer-docs/snippets-and-scaffolding.md`, `developer-docs/source-index.md`, `developer-docs/templates.md`, `developer-docs/testing-debugging-and-logs.md`, `docs/ai.md`, `docs/bench-and-sites.md`, `docs/ci-validation.md`, `docs/editor-intelligence.md`, `docs/explorer-and-doctype-inspector.md`, `docs/gif/frappe_intellisense.gif`, `docs/gif/frappe_tree_view.gif`, `docs/live-site-workbench.md`, `docs/snippets-and-scaffolding.md`, `docs/templates.md`, `docs/testing-debugging-and-logs.md`, `skills/erpnext-safe-extensions/SKILL.md`, `skills/frappe-client-scripts/SKILL.md`, `skills/frappe-controllers/SKILL.md`, `skills/frappe-patches-and-fixtures/SKILL.md`, `skills/frappe-queries-and-perf/SKILL.md`, `skills/frappe-workspace.instructions.md`.

### Implementation requirements

Documentation: developer-docs/ai.md; developer-docs/architecture.md; developer-docs/bench-and-explorer.md; developer-docs/editor-intelligence.md; developer-docs/live-site-workbench.md; developer-docs/protocols.md; developer-docs/security.md; developer-docs/snippets-and-scaffolding.md; developer-docs/source-index.md; developer-docs/templates.md; developer-docs/testing-debugging-and-logs.md; docs/ai.md; docs/bench-and-sites.md; docs/ci-validation.md; docs/editor-intelligence.md; docs/explorer-and-doctype-inspector.md; docs/gif/frappe_intellisense.gif; docs/gif/frappe_tree_view.gif; docs/live-site-workbench.md; docs/snippets-and-scaffolding.md; docs/templates.md; docs/testing-debugging-and-logs.md; skills/erpnext-safe-extensions/SKILL.md; skills/frappe-client-scripts/SKILL.md; skills/frappe-controllers/SKILL.md; skills/frappe-patches-and-fixtures/SKILL.md; skills/frappe-queries-and-perf/SKILL.md; skills/frappe-workspace.instructions.md.

**Exit:** One exact page/topic at a time; retain already verified text. DOC-01 links, examples, actual build and review. Reference-only paths require separate explicit amendment. Internal status never published.

### Exact admitted documentation destinations

| path | group | feature_ids | rule_ids | action_ids | first_release_route | disposition | source | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| developer-docs/ai.md | D-DOMAIN | F074 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/ai.md | NOT RUN |
| developer-docs/architecture.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/architecture.md | NOT RUN |
| developer-docs/bench-and-explorer.md | D-DOMAIN | F001; F002; F003; F004; F006; F007; F008; F009; F010; F011; F012; F013; F014; F015; F016; F062; F063; F069; F070; F075; F077 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/bench-and-explorer.md | NOT RUN |
| developer-docs/editor-intelligence.md | D-DOMAIN | F018; F019; F020; F021; F034; F036; F038; F039; F040; F041; F076; F079 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/editor-intelligence.md | NOT RUN |
| developer-docs/live-site-workbench.md | D-DOMAIN | F066; F067; F068; F069; F080 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/live-site-workbench.md | NOT RUN |
| developer-docs/protocols.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/protocols.md | NOT RUN |
| developer-docs/security.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/security.md | NOT RUN |
| developer-docs/snippets-and-scaffolding.md | D-DOMAIN | F005; F022; F023; F024; F025; F026; F027; F028; F029; F030; F031; F032; F033; F071; F072; F073 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/snippets-and-scaffolding.md | NOT RUN |
| developer-docs/source-index.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/source-index.md | NOT RUN |
| developer-docs/templates.md | D-DOMAIN | F042; F043; F044 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/templates.md | NOT RUN |
| developer-docs/testing-debugging-and-logs.md | D-DOMAIN | F045; F046; F047; F048; F064; F065 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/testing-debugging-and-logs.md | NOT RUN |
| docs/ai.md | D-DOMAIN | F074 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/ai.md | NOT RUN |
| docs/bench-and-sites.md | D-DOMAIN | F001; F002; F003; F004; F006; F007; F008; F009; F010; F011; F012; F013; F014; F075 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/bench-and-sites.md | NOT RUN |
| docs/ci-validation.md | D-DOMAIN | F078 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/ci-validation.md | NOT RUN |
| docs/editor-intelligence.md | D-DOMAIN | F008; F018; F019; F020; F021; F034; F036; F038; F039; F040; F041; F062; F076; F079 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/editor-intelligence.md | NOT RUN |
| docs/explorer-and-doctype-inspector.md | D-DOMAIN | F015; F016; F062; F063; F069; F070; F077 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/explorer-and-doctype-inspector.md | NOT RUN |
| docs/gif/frappe_intellisense.gif | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/gif/frappe_intellisense.gif | NOT RUN |
| docs/gif/frappe_tree_view.gif | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/gif/frappe_tree_view.gif | NOT RUN |
| docs/live-site-workbench.md | D-DOMAIN | F066; F067; F068; F069; F080 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/live-site-workbench.md | NOT RUN |
| docs/snippets-and-scaffolding.md | D-DOMAIN | F005; F022; F023; F024; F025; F026; F027; F028; F029; F030; F031; F032; F033; F071; F072; F073 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/snippets-and-scaffolding.md | NOT RUN |
| docs/templates.md | D-DOMAIN | F042; F043; F044 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/templates.md | NOT RUN |
| docs/testing-debugging-and-logs.md | D-DOMAIN | F045; F046; F047; F048; F064; F065 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/testing-debugging-and-logs.md | NOT RUN |
| skills/erpnext-safe-extensions/SKILL.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#skills/erpnext-safe-extensions/SKILL.md | NOT RUN |
| skills/frappe-client-scripts/SKILL.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#skills/frappe-client-scripts/SKILL.md | NOT RUN |
| skills/frappe-controllers/SKILL.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#skills/frappe-controllers/SKILL.md | NOT RUN |
| skills/frappe-patches-and-fixtures/SKILL.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#skills/frappe-patches-and-fixtures/SKILL.md | NOT RUN |
| skills/frappe-queries-and-perf/SKILL.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#skills/frappe-queries-and-perf/SKILL.md | NOT RUN |
| skills/frappe-workspace.instructions.md | D-DOMAIN |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#skills/frappe-workspace.instructions.md | NOT RUN |


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| developer-docs/ai.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/architecture.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/bench-and-explorer.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/protocols.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/security.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/source-index.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/templates.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/ai.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/bench-and-sites.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/ci-validation.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/editor-intelligence.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/explorer-and-doctype-inspector.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/gif/frappe_intellisense.gif | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/gif/frappe_tree_view.gif | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/live-site-workbench.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/snippets-and-scaffolding.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/templates.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/testing-debugging-and-logs.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| skills/erpnext-safe-extensions/SKILL.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| skills/frappe-client-scripts/SKILL.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| skills/frappe-controllers/SKILL.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| skills/frappe-patches-and-fixtures/SKILL.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| skills/frappe-queries-and-perf/SKILL.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| skills/frappe-workspace.instructions.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `D-DOMAIN` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task D-DIAG -->

## 90 — D-DIAG: Diagnostics documentation continuity

Prerequisite: D-DOMAIN. Components: DOC.  Resource budgets: see governing contract.

### Required tests

**Task:** D-DIAG. 0 local planned node bindings (counts include parent oracle verifiers and scoped witnesses, not independent executed cases). This is a receipt/review gate, not authorization to create test source. Use exact existing owner results, actual pinned environment and source/lock/artifact identity; no new test count or simulated PASS.


**Documentation destination correction:** `developer-docs/dev.md`, `developer-docs/publish.md`, `developer-docs/registry.md` are the current destinations supported by frozen permanent-doc evidence. The corresponding `docs/` paths are retired; exact page authorization is still necessary. Preserve original route identities; do not create legacy pages.

### SIDX-01 — diagnostics documentation

Describe lazy selected SQLite slot and typed observation queries, private candidate overlay, exact capture/currentness and partial/unavailable coverage. Remove claims of retained complete COW snapshots and closed-workspace result maps. Rule IDs, defaults, diagnostic conditions and quick-action safety unchanged. Actual runtime measurements not yet available.

Reconcile existing diagnostic rule and quick-action documentation against actual current registry, executable/held offers, exact evidence and installed capabilities. Preserve rule/action IDs, supported ranges, safe examples, user/developer separation. First-release mandatory docs must already have been addressed by WP-07; close only remaining integrated changes.

Exact documentation destinations (each requires separately admitted page/topic): `developer-docs/diagnostics/README.md`, `developer-docs/diagnostics/architecture.md`, `developer-docs/diagnostics/configuration.md`, `developer-docs/diagnostics/quick-actions.md`, `developer-docs/diagnostics/rules/api.md`, `developer-docs/diagnostics/rules/correctness.md`, `developer-docs/diagnostics/rules/doctype.md`, `developer-docs/diagnostics/rules/fixtures.md`, `developer-docs/diagnostics/rules/hooks.md`, `developer-docs/diagnostics/rules/patches.md`, `developer-docs/diagnostics/rules/performance.md`, `developer-docs/diagnostics/rules/quality.md`, `developer-docs/diagnostics/rules/reports.md`, `developer-docs/diagnostics/rules/security.md`, `developer-docs/diagnostics/rules/system.md`, `developer-docs/diagnostics/rules/transactions.md`, `developer-docs/diagnostics/rules/translations.md`, `developer-docs/diagnostics/rules/ux.md`, `developer-docs/diagnostics/testing.md`, `developer-docs/diagnostics/validation.md`, `developer-docs/registry.md`, `docs/diagnostics/README.md`, `docs/diagnostics/configuration.md`, `docs/diagnostics/quick-actions.md`, `docs/diagnostics/rules/api.md`, `docs/diagnostics/rules/correctness.md`, `docs/diagnostics/rules/doctype.md`, `docs/diagnostics/rules/fixtures.md`, `docs/diagnostics/rules/hooks.md`, `docs/diagnostics/rules/patches.md`, `docs/diagnostics/rules/performance.md`, `docs/diagnostics/rules/quality.md`, `docs/diagnostics/rules/reports.md`, `docs/diagnostics/rules/security.md`, `docs/diagnostics/rules/system.md`, `docs/diagnostics/rules/transactions.md`, `docs/diagnostics/rules/translations.md`, `docs/diagnostics/rules/ux.md`, `developer-docs/registry.md`.

### Implementation requirements

Documentation: developer-docs/diagnostics/README.md; developer-docs/diagnostics/architecture.md; developer-docs/diagnostics/configuration.md; developer-docs/diagnostics/quick-actions.md; developer-docs/diagnostics/rules/api.md; developer-docs/diagnostics/rules/correctness.md; developer-docs/diagnostics/rules/doctype.md; developer-docs/diagnostics/rules/fixtures.md; developer-docs/diagnostics/rules/hooks.md; developer-docs/diagnostics/rules/patches.md; developer-docs/diagnostics/rules/performance.md; developer-docs/diagnostics/rules/quality.md; developer-docs/diagnostics/rules/reports.md; developer-docs/diagnostics/rules/security.md; developer-docs/diagnostics/rules/system.md; developer-docs/diagnostics/rules/transactions.md; developer-docs/diagnostics/rules/translations.md; developer-docs/diagnostics/rules/ux.md; developer-docs/diagnostics/testing.md; developer-docs/diagnostics/validation.md; developer-docs/registry.md; docs/diagnostics/README.md; docs/diagnostics/configuration.md; docs/diagnostics/quick-actions.md; docs/diagnostics/rules/api.md; docs/diagnostics/rules/correctness.md; docs/diagnostics/rules/doctype.md; docs/diagnostics/rules/fixtures.md; docs/diagnostics/rules/hooks.md; docs/diagnostics/rules/patches.md; docs/diagnostics/rules/performance.md; docs/diagnostics/rules/quality.md; docs/diagnostics/rules/reports.md; docs/diagnostics/rules/security.md; docs/diagnostics/rules/system.md; docs/diagnostics/rules/transactions.md; docs/diagnostics/rules/translations.md; docs/diagnostics/rules/ux.md; developer-docs/registry.md.

**Exit:** One exact page/topic at a time; retain already verified text. DOC-01 links, examples, actual build and review. Reference-only paths require separate explicit amendment. Internal status never published.

### Exact admitted documentation destinations

| path | group | feature_ids | rule_ids | action_ids | first_release_route | disposition | source | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| developer-docs/diagnostics/README.md | D-DIAG | F017; F035; F037; F049; F050; F051; F052; F053; F054; F055; F056; F057; F058; F059; F060; F061 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/README.md | NOT RUN |
| developer-docs/diagnostics/architecture.md | D-DIAG |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/architecture.md | NOT RUN |
| developer-docs/diagnostics/configuration.md | D-DIAG |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/configuration.md | NOT RUN |
| developer-docs/diagnostics/quick-actions.md | D-DIAG | F035; F037; F049; F050; F051; F052; F053; F054; F055; F056; F057; F058; F059; F060; F061 |  | frappe.fix.add-fixture-filter; frappe.fix.add-rate-limiter; frappe.fix.annotate-endpoint-parameter; frappe.fix.correct-patch-section; frappe.fix.disable-global-rule; frappe.fix.enforce-permission-throw; frappe.fix.enqueue-after-commit; frappe.fix.extract-translation-whitespace; frappe.fix.format-js-after-translation; frappe.fix.format-python-after-translation; frappe.fix.install-app; frappe.fix.keyword-orderby; frappe.fix.merge-translation-literal; frappe.fix.open-app-config; frappe.fix.parameterize-sql; frappe.fix.register-patch; frappe.fix.remove-debug-argument; frappe.fix.remove-duplicate-key; frappe.fix.remove-empty-translation; frappe.fix.remove-manual-commit; frappe.fix.remove-placeholder-wrapper; frappe.fix.rename-keyword; frappe.fix.replace-asset; frappe.fix.replace-cache-method; frappe.fix.replace-call-target; frappe.fix.replace-compatible-api; frappe.fix.replace-compatible-hook; frappe.fix.replace-cur-frm; frappe.fix.replace-doctype; frappe.fix.replace-field; frappe.fix.replace-hook-key; frappe.fix.replace-hook-target; frappe.fix.replace-schema-reference; frappe.fix.reset-app-override; frappe.fix.restrict-http-methods; frappe.fix.review-finding; frappe.fix.scaffold-patch; frappe.fix.scope-realtime-event; frappe.fix.separate-report-option; frappe.fix.set-app-rule-severity; frappe.fix.single-read; frappe.fix.single-write; frappe.fix.stringify-exception; frappe.fix.supply-required-arguments; frappe.fix.suppress-app; frappe.fix.suppress-file; frappe.fix.suppress-occurrence; frappe.fix.unwrap-get-doc-dict; frappe.fix.use-fresh-document; frappe.fix.use-includes; frappe.fix.use-local-proxy; frappe.fix.use-test-whitelist; frappe.fix.wrap-label-translation; frappe.fix.wrap-report-label; frappe.fix.wrap-user-message | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/quick-actions.md | NOT RUN |
| developer-docs/diagnostics/rules/api.md | D-DIAG |  | FR-API-001; FR-API-002; FR-API-003; FR-API-004; FR-API-005; FR-API-006; FR-API-007 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/api.md | NOT RUN |
| developer-docs/diagnostics/rules/correctness.md | D-DIAG |  | FR-CR-001; FR-CR-002; FR-CR-003; FR-CR-004; FR-CR-005; FR-CR-006; FR-CR-007; FR-CR-008; FR-CR-009; FR-CR-010; FR-CR-011; FR-CR-012; FR-DT-001 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/correctness.md | NOT RUN |
| developer-docs/diagnostics/rules/doctype.md | D-DIAG |  | FR-DT-001; FR-DT-002; FR-DT-003; FR-DT-004; FR-DT-005; FR-DT-006; FR-DT-007 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/doctype.md | NOT RUN |
| developer-docs/diagnostics/rules/fixtures.md | D-DIAG |  | FR-FX-001 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/fixtures.md | NOT RUN |
| developer-docs/diagnostics/rules/hooks.md | D-DIAG |  | FR-API-001; FR-HK-001; FR-HK-002; FR-HK-003; FR-HK-004; FR-HK-005; FR-HK-006; FR-HK-007; FR-HK-008; FR-HK-009; FR-HK-010; FR-HK-011; FR-HK-012; FR-HK-013; FR-HK-014; FR-HK-015; FR-HK-016 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/hooks.md | NOT RUN |
| developer-docs/diagnostics/rules/patches.md | D-DIAG |  | FR-PT-001; FR-PT-002; FR-PT-003; FR-PT-004 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/patches.md | NOT RUN |
| developer-docs/diagnostics/rules/performance.md | D-DIAG |  | FR-PF-001 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/performance.md | NOT RUN |
| developer-docs/diagnostics/rules/quality.md | D-DIAG |  | FR-QL-001; FR-QL-002; FR-QL-003; FR-QL-004; FR-QL-005; FR-QL-006 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/quality.md | NOT RUN |
| developer-docs/diagnostics/rules/reports.md | D-DIAG |  | FR-RP-001; FR-RP-002 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/reports.md | NOT RUN |
| developer-docs/diagnostics/rules/security.md | D-DIAG |  | FR-SEC-001; FR-SEC-002; FR-SEC-003; FR-SEC-004; FR-SEC-005; FR-SEC-006; FR-SEC-007; FR-SEC-008; FR-SEC-009; FR-SEC-010; FR-SEC-011; FR-SEC-012; FR-SEC-013; FR-SEC-014; FR-SEC-015 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/security.md | NOT RUN |
| developer-docs/diagnostics/rules/system.md | D-DIAG |  | FR-CR-004; FR-DT-003; FR-SYS-001; FR-SYS-002 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/system.md | NOT RUN |
| developer-docs/diagnostics/rules/transactions.md | D-DIAG |  | FR-TX-001; FR-TX-002; FR-TX-003; FR-TX-004 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/transactions.md | NOT RUN |
| developer-docs/diagnostics/rules/translations.md | D-DIAG |  | FR-TR-001; FR-TR-002; FR-TR-003; FR-TR-004; FR-TR-005; FR-TR-006; FR-TR-007 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/translations.md | NOT RUN |
| developer-docs/diagnostics/rules/ux.md | D-DIAG |  | FR-UX-001; FR-UX-002 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/rules/ux.md | NOT RUN |
| developer-docs/diagnostics/testing.md | D-DIAG |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/testing.md | NOT RUN |
| developer-docs/diagnostics/validation.md | D-DIAG |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#developer-docs/diagnostics/validation.md | NOT RUN |
| developer-docs/registry.md | D-DIAG |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Moved destination — exact doc-only amendment; actual authorization required | round-c/C01-documentation-destinations.csv#developer-docs/registry.md | NOT RUN |
| docs/diagnostics/README.md | D-DIAG | F017; F035; F037; F049; F050; F051; F052; F053; F054; F055; F056; F057; F058; F059; F060; F061 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/diagnostics/README.md | NOT RUN |
| docs/diagnostics/configuration.md | D-DIAG |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/configuration.md | NOT RUN |
| docs/diagnostics/quick-actions.md | D-DIAG | F035; F037; F049; F050; F051; F052; F053; F054; F055; F056; F057; F058; F059; F060; F061 |  | frappe.fix.add-fixture-filter; frappe.fix.add-rate-limiter; frappe.fix.annotate-endpoint-parameter; frappe.fix.correct-patch-section; frappe.fix.disable-global-rule; frappe.fix.enforce-permission-throw; frappe.fix.enqueue-after-commit; frappe.fix.extract-translation-whitespace; frappe.fix.format-js-after-translation; frappe.fix.format-python-after-translation; frappe.fix.install-app; frappe.fix.keyword-orderby; frappe.fix.merge-translation-literal; frappe.fix.open-app-config; frappe.fix.parameterize-sql; frappe.fix.register-patch; frappe.fix.remove-debug-argument; frappe.fix.remove-duplicate-key; frappe.fix.remove-empty-translation; frappe.fix.remove-manual-commit; frappe.fix.remove-placeholder-wrapper; frappe.fix.rename-keyword; frappe.fix.replace-asset; frappe.fix.replace-cache-method; frappe.fix.replace-call-target; frappe.fix.replace-compatible-api; frappe.fix.replace-compatible-hook; frappe.fix.replace-cur-frm; frappe.fix.replace-doctype; frappe.fix.replace-field; frappe.fix.replace-hook-key; frappe.fix.replace-hook-target; frappe.fix.replace-schema-reference; frappe.fix.reset-app-override; frappe.fix.restrict-http-methods; frappe.fix.review-finding; frappe.fix.scaffold-patch; frappe.fix.scope-realtime-event; frappe.fix.separate-report-option; frappe.fix.set-app-rule-severity; frappe.fix.single-read; frappe.fix.single-write; frappe.fix.stringify-exception; frappe.fix.supply-required-arguments; frappe.fix.suppress-app; frappe.fix.suppress-file; frappe.fix.suppress-occurrence; frappe.fix.unwrap-get-doc-dict; frappe.fix.use-fresh-document; frappe.fix.use-includes; frappe.fix.use-local-proxy; frappe.fix.use-test-whitelist; frappe.fix.wrap-label-translation; frappe.fix.wrap-report-label; frappe.fix.wrap-user-message | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/diagnostics/quick-actions.md | NOT RUN |
| docs/diagnostics/rules/api.md | D-DIAG |  | FR-API-001; FR-API-002; FR-API-003; FR-API-004; FR-API-005; FR-API-006; FR-API-007 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/api.md | NOT RUN |
| docs/diagnostics/rules/correctness.md | D-DIAG |  | FR-CR-001; FR-CR-002; FR-CR-003; FR-CR-004; FR-CR-005; FR-CR-006; FR-CR-007; FR-CR-008; FR-CR-009; FR-CR-010; FR-CR-011; FR-CR-012 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/correctness.md | NOT RUN |
| docs/diagnostics/rules/doctype.md | D-DIAG |  | FR-DT-001; FR-DT-002; FR-DT-003; FR-DT-004; FR-DT-005; FR-DT-006; FR-DT-007 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/doctype.md | NOT RUN |
| docs/diagnostics/rules/fixtures.md | D-DIAG |  | FR-FX-001 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/fixtures.md | NOT RUN |
| docs/diagnostics/rules/hooks.md | D-DIAG |  | FR-HK-001; FR-HK-002; FR-HK-003; FR-HK-004; FR-HK-005; FR-HK-006; FR-HK-007; FR-HK-008; FR-HK-009; FR-HK-010; FR-HK-011; FR-HK-012; FR-HK-013; FR-HK-014; FR-HK-015; FR-HK-016 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/hooks.md | NOT RUN |
| docs/diagnostics/rules/patches.md | D-DIAG |  | FR-PT-001; FR-PT-002; FR-PT-003; FR-PT-004 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/patches.md | NOT RUN |
| docs/diagnostics/rules/performance.md | D-DIAG |  | FR-PF-001 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/performance.md | NOT RUN |
| docs/diagnostics/rules/quality.md | D-DIAG |  | FR-QL-001; FR-QL-002; FR-QL-003; FR-QL-004; FR-QL-005; FR-QL-006 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/quality.md | NOT RUN |
| docs/diagnostics/rules/reports.md | D-DIAG |  | FR-RP-001; FR-RP-002 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/reports.md | NOT RUN |
| docs/diagnostics/rules/security.md | D-DIAG |  | FR-SEC-001; FR-SEC-002; FR-SEC-003; FR-SEC-004; FR-SEC-005; FR-SEC-006; FR-SEC-007; FR-SEC-008; FR-SEC-009; FR-SEC-010; FR-SEC-011; FR-SEC-012; FR-SEC-013; FR-SEC-014; FR-SEC-015 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/security.md | NOT RUN |
| docs/diagnostics/rules/system.md | D-DIAG |  | FR-SYS-001; FR-SYS-002 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/system.md | NOT RUN |
| docs/diagnostics/rules/transactions.md | D-DIAG |  | FR-TX-001; FR-TX-002; FR-TX-003; FR-TX-004 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/transactions.md | NOT RUN |
| docs/diagnostics/rules/translations.md | D-DIAG |  | FR-TR-001; FR-TR-002; FR-TR-003; FR-TR-004; FR-TR-005; FR-TR-006; FR-TR-007 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/translations.md | NOT RUN |
| docs/diagnostics/rules/ux.md | D-DIAG |  | FR-UX-001; FR-UX-002 |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#docs/diagnostics/rules/ux.md | NOT RUN |
| docs/registry.md (RETIRED — developer-docs/registry.md) | D-DIAG |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Retired destination; new path only under exact amendment | round-c/C01-documentation-destinations.csv#docs/registry.md | NOT RUN |


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| developer-docs/diagnostics/README.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/diagnostics/quick-actions.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/diagnostics/README.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/diagnostics/quick-actions.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/registry.md (RETIRED — developer-docs/registry.md) | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Retired destination; no write; no retired paths or unapproved move/alias |


### Acceptance tests

Execute tests assigned to `D-DIAG` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task D-INTERNAL -->

## 91 — D-INTERNAL: Internal requirements traceability

Prerequisite: D-DIAG. Components: DOC.  Resource budgets: see governing contract.

### Required tests

**Task:** D-INTERNAL. 0 local planned node bindings (counts include parent oracle verifiers and scoped witnesses, not independent executed cases). This is a receipt/review gate, not authorization to create test source. Use exact existing owner results, actual pinned environment and source/lock/artifact identity; no new test count or simulated PASS.


### RINT-01 — developer integration documentation verification
Reconcile existing architecture/protocol/security/Bench/Explorer/live-site/AI docs to the actual registered command, owner and route contracts in S01–S03 and owning features; include private named route authorization, C20 lifecycle and SIDX pagination; no raw renderer path/command, no generic live MCP route, no unqualified native support. The current human-readable documentation is available; preserve its existing destinations. No new public API or source plan dependency.

### SIDX-01 — developer documentation reconciliation (existing checkpoint)

Replace obsolete resident COW/storage claims in `developer-docs/source-index.md`, `developer-docs/architecture.md`, `developer-docs/diagnostics/architecture.md`, `developer-docs/diagnostics/validation.md`, `developer-docs/diagnostics/testing.md`, `developer-docs/protocols.md` and corresponding existing developer guides. Current target: C05 normalized SQLite, explicit captured read lease and per-source overlays, typed SQL reverse observations, no full file/symbol/schema/DTO mirrors; `frappe/get_data` internal paging, WAL lifecycle and actual memory evidence. Revise COW diagrams/tests to transaction/overlay parity, preserve all rule/provider user semantics and UI wireframes. Use the supplied current human-readable pages; do not replace them with older frozen copies. Verify exact final path/destination at D-* and update only admitted existing files. Keep original frozen docs unchanged.

Update exact internal requirements/acceptance evidence and owning links against the single active tracker. Keep planning IDs, historical receipts and audit records out of reader-facing documentation; preserve them in the authority and internal evidence. No broad source or documentation rewrite.

Exact documentation destinations (each requires separately admitted page/topic): `requirements.md`, `requirements/README.md`, `requirements/diagnostics/README.md`, `requirements/diagnostics/architecture.md`, `requirements/diagnostics/configuration.md`, `requirements/diagnostics/quick-actions.md`, `requirements/diagnostics/rule-catalog.md`, `requirements/diagnostics/rules/api.md`, `requirements/diagnostics/rules/correctness.md`, `requirements/diagnostics/rules/doctype.md`, `requirements/diagnostics/rules/fixtures.md`, `requirements/diagnostics/rules/hooks.md`, `requirements/diagnostics/rules/patches.md`, `requirements/diagnostics/rules/performance.md`, `requirements/diagnostics/rules/quality.md`, `requirements/diagnostics/rules/reports.md`, `requirements/diagnostics/rules/security.md`, `requirements/diagnostics/rules/system.md`, `requirements/diagnostics/rules/transactions.md`, `requirements/diagnostics/rules/translations.md`, `requirements/diagnostics/rules/ux.md`, `requirements/diagnostics/testing.md`, `requirements/diagnostics/validation.md`, `requirements/features/feature-tracker.md`.

### Implementation requirements

Documentation: requirements.md; requirements/README.md; requirements/diagnostics/README.md; requirements/diagnostics/architecture.md; requirements/diagnostics/configuration.md; requirements/diagnostics/quick-actions.md; requirements/diagnostics/rule-catalog.md; requirements/diagnostics/rules/api.md; requirements/diagnostics/rules/correctness.md; requirements/diagnostics/rules/doctype.md; requirements/diagnostics/rules/fixtures.md; requirements/diagnostics/rules/hooks.md; requirements/diagnostics/rules/patches.md; requirements/diagnostics/rules/performance.md; requirements/diagnostics/rules/quality.md; requirements/diagnostics/rules/reports.md; requirements/diagnostics/rules/security.md; requirements/diagnostics/rules/system.md; requirements/diagnostics/rules/transactions.md; requirements/diagnostics/rules/translations.md; requirements/diagnostics/rules/ux.md; requirements/diagnostics/testing.md; requirements/diagnostics/validation.md; requirements/features/feature-tracker.md.

**Exit:** One exact page/topic at a time; retain already verified text. DOC-01 links, examples, actual build and review. Reference-only paths require separate explicit amendment. Internal status never published.

### Exact admitted documentation destinations

| path | group | feature_ids | rule_ids | action_ids | first_release_route | disposition | source | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| requirements.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | REFERENCE ONLY — outside RF-P03 ledger; separate exact path amendment before any write | round-c/C01-documentation-destinations.csv#requirements.md | NOT RUN |
| requirements/README.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/README.md | NOT RUN |
| requirements/diagnostics/README.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/README.md | NOT RUN |
| requirements/diagnostics/architecture.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/architecture.md | NOT RUN |
| requirements/diagnostics/configuration.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/configuration.md | NOT RUN |
| requirements/diagnostics/quick-actions.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/quick-actions.md | NOT RUN |
| requirements/diagnostics/rule-catalog.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rule-catalog.md | NOT RUN |
| requirements/diagnostics/rules/api.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/api.md | NOT RUN |
| requirements/diagnostics/rules/correctness.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/correctness.md | NOT RUN |
| requirements/diagnostics/rules/doctype.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/doctype.md | NOT RUN |
| requirements/diagnostics/rules/fixtures.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/fixtures.md | NOT RUN |
| requirements/diagnostics/rules/hooks.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/hooks.md | NOT RUN |
| requirements/diagnostics/rules/patches.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/patches.md | NOT RUN |
| requirements/diagnostics/rules/performance.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/performance.md | NOT RUN |
| requirements/diagnostics/rules/quality.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/quality.md | NOT RUN |
| requirements/diagnostics/rules/reports.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/reports.md | NOT RUN |
| requirements/diagnostics/rules/security.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/security.md | NOT RUN |
| requirements/diagnostics/rules/system.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/system.md | NOT RUN |
| requirements/diagnostics/rules/transactions.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/transactions.md | NOT RUN |
| requirements/diagnostics/rules/translations.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/translations.md | NOT RUN |
| requirements/diagnostics/rules/ux.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/rules/ux.md | NOT RUN |
| requirements/diagnostics/testing.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/testing.md | NOT RUN |
| requirements/diagnostics/validation.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/diagnostics/validation.md | NOT RUN |
| requirements/features/feature-tracker.md | D-INTERNAL |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#requirements/features/feature-tracker.md | NOT RUN |


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| requirements/README.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/README.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/architecture.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/configuration.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/quick-actions.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rule-catalog.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/api.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/correctness.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/doctype.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/fixtures.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/hooks.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/patches.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/performance.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/quality.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/reports.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/security.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/system.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/transactions.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/translations.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/rules/ux.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/testing.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/diagnostics/validation.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| requirements/features/feature-tracker.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `D-INTERNAL` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task D-RELEASE -->

## 92 — D-RELEASE: Overview, release and support documentation

Prerequisite: D-INTERNAL. Components: DOC.  Resource budgets: see governing contract.

### Qualification requirements

**Support claims gate.** State only actually qualified artifact target, exact framework/app/Bench version and supported interpreter/ABI, host and topology cells, observed UI behavior and admitted paths. Unknown F021 and unavailable UI artifacts remain explicitly limited in internal tracking; public docs do not claim completeness/pixel identity/unsupported features. Current conditional SIDX schema decision and immutable per-target publish procedure govern. Verify actual final readable docs when supplied; exact byte/link/anchor/example and publish-claim proof remains pending. No recreated source planning documents or release authorization.


### Required tests

**Task:** D-RELEASE. 0 local planned node bindings (counts include parent oracle verifiers and scoped witnesses, not independent executed cases). This is a receipt/review gate, not authorization to create test source. Use exact existing owner results, actual pinned environment and source/lock/artifact identity; no new test count or simulated PASS.


**Documentation destination correction:** `developer-docs/dev.md`, `developer-docs/publish.md`, `developer-docs/registry.md` are the current destinations supported by frozen permanent-doc evidence. The corresponding `docs/` paths are retired; exact page authorization is still necessary. Preserve original route identities; do not create legacy pages.

Verify overview, support, release and contribution documentation using qualified platform and artifact evidence. Do not advertise candidate cells as supported. Review actual packaging commands, version and status; no new dependencies, publication or replacement of historical change records.

Exact documentation destinations (each requires separately admitted page/topic): `.devcontainer/README.md`, `CHANGELOG.md`, `README.md`, `SUPPORT.md`, `developer-docs/dev.md`, `developer-docs/publish.md`, `developer-docs/verification-and-release.md`, `developer-docs/dev.md`, `docs/features.md`, `docs/getting-started.md`, `docs/index.md`, `developer-docs/publish.md`, `docs/troubleshooting.md`.

### Implementation requirements

Documentation: .devcontainer/README.md; CHANGELOG.md; README.md; SUPPORT.md; developer-docs/dev.md; developer-docs/publish.md; developer-docs/verification-and-release.md; developer-docs/dev.md; docs/features.md; docs/getting-started.md; docs/index.md; developer-docs/publish.md; docs/troubleshooting.md.

**Exit:** One exact page/topic at a time; retain already verified text. DOC-01 links, examples, actual build and review. Reference-only paths require separate explicit amendment. Internal status never published.

### Exact admitted documentation destinations

| path | group | feature_ids | rule_ids | action_ids | first_release_route | disposition | source | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| .devcontainer/README.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#.devcontainer/README.md | NOT RUN |
| CHANGELOG.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#CHANGELOG.md | NOT RUN |
| README.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#README.md | NOT RUN |
| SUPPORT.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#SUPPORT.md | NOT RUN |
| developer-docs/dev.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Moved destination — exact doc-only amendment; actual authorization required | round-c/C01-documentation-destinations.csv#developer-docs/dev.md | NOT RUN |
| developer-docs/publish.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Moved destination — exact doc-only amendment; actual authorization required | round-c/C01-documentation-destinations.csv#developer-docs/publish.md | NOT RUN |
| developer-docs/verification-and-release.md | D-RELEASE | F078 |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#developer-docs/verification-and-release.md | NOT RUN |
| docs/dev.md (RETIRED — developer-docs/dev.md) | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Retired destination; new path only under exact amendment | round-c/C01-documentation-destinations.csv#docs/dev.md | NOT RUN |
| docs/features.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/features.md | NOT RUN |
| docs/getting-started.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/getting-started.md | NOT RUN |
| docs/index.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/index.md | NOT RUN |
| docs/publish.md (RETIRED — developer-docs/publish.md) | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Retired destination; new path only under exact amendment | round-c/C01-documentation-destinations.csv#docs/publish.md | NOT RUN |
| docs/troubleshooting.md | D-RELEASE |  |  |  | WP-07 where applicable to diagnostics; own release-scope admission, never wait for later features | Update the existing documentation at this destination | round-c/C01-documentation-destinations.csv#docs/troubleshooting.md | NOT RUN |


### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| .devcontainer/README.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| CHANGELOG.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| README.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| SUPPORT.md | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| developer-docs/verification-and-release.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/dev.md (RETIRED — developer-docs/dev.md) | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Retired destination; no write; no retired paths or unapproved move/alias |
| docs/features.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/getting-started.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/index.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |
| docs/publish.md (RETIRED — developer-docs/publish.md) | scoped MODIFY / retain if already sufficient | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Retired destination; no write; no retired paths or unapproved move/alias |
| docs/troubleshooting.md | conditional CREATE or reuse existing owner | DOC | One explicitly selected documentation page/topic only; verified feature/rule/action anchors; no source or packaging edits. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `D-RELEASE` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-PACK -->

## 93 — I-PACK: Integrated package acceptance preparation

Prerequisite: D-RELEASE. Components: PACKAGE VERIFY.  Resource budgets: B22 B23 B24 B27 B28.

### Qualification requirements

**Test-only preparation and immutable package gate.** SIDX-T48 is authored/prepared only here if not already present, with implementation scope for `python/tests/diagnostics/test_sqlite_index.py` limited to `test_integrated_memory_and_parity` and its necessary test-only fixture join. Do not alter production behavior, other SIDX tests, or introduce additional test identities. It is executed only at I-FINAL against the exact installed qualified final candidate; retain original fixture/oracle and RVER node. This narrow path admission replaces the accidental I-FINAL MODIFY admission, which is now verification only. If the test cannot be prepared in this ceiling, request exact correction to this owning checkpoint; do not write at I-FINAL. Rejoin P22 exact per-target two-stage archive, lock, installed origin/ABI/minimum host, manifests and qualification receipts on final candidate; changed build/environment invalidates affected receipt, no silent transfer. I-PACK may do only original package-scope corrections and the separately authorized T48 test-only preparation; no publication or dependency regeneration.


### Required tests

**Task:** I-PACK. 0 local planned node bindings (counts include parent oracle verifiers and scoped witnesses, not independent executed cases). This is a receipt/review gate, not authorization to create test source. Use exact existing owner results, actual pinned environment and source/lock/artifact identity; no new test count or simulated PASS.


### RINT-01 — package reachability verification
Verify actual packaged manifest command/menu/view/notebook contributions match real activation and route registrations, no dead later feature entries, native min-host availability, and exact immutable artifact identity. Existing source tests do not prove installed host support. No new dependencies or installer fallback. Reuse approved qualification matrix and publish exact verified artifacts only.

Prepare the integrated candidate using the already qualified pinned build and package verification. Review exact package contents, entrypoints, manifest and workflow requirements; admit only the narrow conditional packaging corrections allowed by this slice. No dependency regeneration, publication or broad source remediation. Record exact candidate hash and actual verification evidence.

### Implementation requirements

Documentation: C01 support matrix and P22-B evidence bundle.

**Exit:** Build and verify exact candidate under inherited P22, actual qualified cells only. Keep release verification reproducible; do not publish automatically.

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| package.json | scoped MODIFY / retain if already sufficient | PACKAGE | Only qualified whole-product entrypoint/allowlist verification or its exact regression; preserve pins and native packaging contract; no publish or dependency mutation. | Use only for the specified purpose; no retired paths or compatibility aliases |
| .vscodeignore | scoped MODIFY / retain if already sufficient | PACKAGE | Only qualified whole-product entrypoint/allowlist verification or its exact regression; preserve pins and native packaging contract; no publish or dependency mutation. | Use only for the specified purpose; no retired paths or compatibility aliases |
| build/verify-package.py | conditional CREATE or reuse existing owner | PACKAGE | Only qualified whole-product entrypoint/allowlist verification or its exact regression; preserve pins and native packaging contract; no publish or dependency mutation. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/diagnostics/test_packaging.py | conditional CREATE or reuse existing owner | VERIFY | Only qualified whole-product entrypoint/allowlist verification or its exact regression; preserve pins and native packaging contract; no publish or dependency mutation. | Use only for the specified purpose; no retired paths or compatibility aliases |
| python/tests/test_skills_and_packaging.py | scoped MODIFY / retain if already sufficient | VERIFY | Only qualified whole-product entrypoint/allowlist verification or its exact regression; preserve pins and native packaging contract; no publish or dependency mutation. | Use only for the specified purpose; no retired paths or compatibility aliases |


### Acceptance tests

Execute tests assigned to `I-PACK` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task I-FINAL -->

## 94 — I-FINAL: Integrated product verification and owner release decision

Prerequisite: I-PACK. Components: Existing release and component owners.  Resource budgets: B01; B02; B03; B04; B05; B06; B07; B08; B09; B10; B11; B12; B13; B14; B15; B16; B17; B18; B19; B20; B21; B22; B23; B24; B25; B26; B27; B28; B29; B30.

### Qualification requirements

**Final evidence join — verification only.** Execute existing SIDX-T48 exact node against full qualified product after I-PACK prepared/collected it; missing or failing body returns to I-PACK or owning implementation checkpoint, no new or changed source/test files here. Reconcile all 94 checkpoint evidence states and applicable later-owner joins (not allocation counts) against the exact installed candidate hash, qualified R01–R14, P22 cells, SIDX/CRC/VCP, RINT native host cases, original feature/rule/provider/test identities, documentation and actual memory/security/runtime evidence. Preserve F021 two blocked parents, actual unsupported/unknown cells, all P24/BL Technical verification requirements and original UI fidelity limitations; owner may accept only an explicit qualified release scope, not waive mandatory gates by calling NOT RUN PASS. Current human-readable docs available blocks applicable document closure until recovered. Return exact receipts for owner decision, not automatic publish.


### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_sqlite_index.py` | 1 |


### RINT-01 — installed integration closure
Rejoin exact original F010 dashboard later-owned Desk/recovery/logs, F063 C001–C012 including F069/F070, native notebook and all named live/static routes on exact qualified VSIX. Verify manifest/actual command/view/serializer/controller registration, no duplicates, actual source and tree entry points, explicit auth, wrong-context/replay rejection, stale response/disposal and measured B08–B10/B24/B30. Use original installed-host oracles plus integration-test-bindings.csv; mocks or string presence do not certify runtime support. No new source implementation at final gate; if a path/registration/adapter remains unqualified mark blocked and return owning checkpoint correction, no bypass. All existing P20/VCP/CRC/SIDX Technical verification requirements remain.

### SIDX-01 — final integrated memory and parity

Repeat first-release storage qualification with all later features enabled, native Testing, UI, MCP and CI, actual host/remote topology and two-engine bounds. Verify no full index shifted to TypeScript/webview/native duplicate state. All original and SIDX tests executed in actual qualified environment; 10 plans/94 checkpoints unchanged. No qualification by static counts.

### SIDX-01 — exact added test bindings (NOT RUN)

This is an existing SIDX acceptance identity, not a new case. Prepare its exact test body at I-PACK under the RQUAL-01 narrow separate test-only admission; at I-FINAL execute the existing exact Python node in the compatible local or isolated test environment. No source/test writes at I-FINAL. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T48 — `python/tests/diagnostics/test_sqlite_index.py::test_integrated_memory_and_parity`**

Fixture: Full installed product same 10k/100k corpus, LSP/MCP/Explorer/Inspector/graph/native Testing and CI, two engines, remote scope

Assert: Repeat T37–T41 with later features; verify no full projection shifted to TS/renderer; exact original tests and all amended test IDs pass only on actual evidence.

Preserves: RA-15,B01,B22,B24,I-FINAL. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/tests/diagnostics/test_sqlite_index.py` | VERIFY | EXECUTE existing SIDX-T48 only; NO write at I-FINAL. Prepare the test at I-PACK. |

Verification-only integrated acceptance of the exact qualified candidate: run applicable tests and cross-feature gates using actual local development environment/host receipts, compare feature, rule, provider, docs, platform and resource obligations against the existing tracker. Preserve explicit blocked/unqualified features including F021; no source edits. Fix failures in their owning code and rerun affected tests. Return decision inputs for owner release; never publish automatically.

### Implementation requirements

Documentation: C01 exact 104 destinations; DOC-01.

**Exit:** All applicable verified scope, actual P21/P22 and C01 evidence, 24 candidate ABI cells not presumed supported; explicit owner release decision; F021 remains blocked. No publish or fix in verification-only gate.

### Permitted file changes

No repository writes in this checkpoint.


### Performance and lifecycle qualification workloads

- **W01 — P22 BASE/PARITY/SMALL/LARGE/LIMIT/REAL:** Exact P22-C/D; do not replace existing generator or counts **Measure:** Inherited exact metrics/semantic assertions (P22-T21–40, CR-C-T23/24).
- **W02 — Two distinct roots: LARGE + SMALL; additional LARGE + LARGE stress:** Pin both corpus/root and trust; alternate selected site; one cold index at a time; exact full results per root. Run both corpus pairs independently, no excluded workload. **Measure:** 3 cold/warm rounds; each engine individual budgets; total host peak/settled; queue wait separately (B01 B02 B22 B23).
- **W03 — Shared-root multi-folder plus incompatible root:** Same root aliases, remote identity mismatch, untrusted folder, 3rd selected root **Measure:** One engine for compatible context, distinct context admission, no lost ownership; count real PIDs (B01 B03 B30).
- **W04 — Inspector and graph on REAL or generated LARGE metadata:** Known schema overrides, high fan-out, cycles, exact edges; five inspector tabs, accessibility **Measure:** 5 warmups +100 requests/operation; first page and full traversal, result counts/provenance; no hidden live fetch (B06 B07 B08 B09 B21 B24).
- **W05 — Editor and cross-language reference scan:** Source-effective metadata, dynamic patterns, long file, lazy lens resolution; same baseline common ops **Measure:** Existing P22 editor targets; record read/parse counts, full reference parity and stale rejection (B04 B05 B21 B27 B29).
- **W06 — MCP/UI/validation mixed pressure:** Initialized validation clients, authenticated sessionless and valid-session non-validation, explicit unknown session, sessionless validation; 2 MiB body boundary, slow pre-classification client, overload/cancel control, expiry/delete mixed requests; metadata-only barrier with open source and subsequent source-ready workspace cursor. **Measure:** Actual handler/thread/lease count, P20 caps and P22 fairness, transport vs service time; exact failed resource_limit validation envelope, existing non-validation behavior, validation-only expiry/delete, no pre-parse control assumption; open partial publish before source-ready and full cursor only after source-ready; no partial persistence, no stale clear. (B02 B04 B11 B12 B26).
- **W07 — Disposable site and Bench process lifecycle:** Pinned exact CLI; parallel reads, conflict migration, create/backup/restore only if qualified, long running start/test; no real production data **Measure:** Actual exit/ownership; output streaming high volume; explicit partial effects; no time cap on legitimate long operation except qualified capability (B13 B14 B15 B16 B18).
- **W08 — Large appended/rotated log, split Unicode, permission change:** Synthetic 100 MiB append, truncation/rotation and slow UI; no real secrets **Measure:** Chunk and ring bounds, redaction, offset provenance, close timers and fd; no full read allocation (B16 B17 B19 B24).
- **W09 — Repeated lifecycle and memory retention:** 1,000 edit/close/restart P22 plus 1,000 view open/hide/close, site switch and cancelled queries **Measure:** Engine + host growth measured separately; no retired resource; actual RSS/native/process tree (B03 B08 B09 B20 B24 B30).
- **W10 — Storage and proof saturation:** LIMIT and two-store same cache, SQLITE_BUSY/full disk, journal/edge limits, cache clear/rebuild **Measure:** P19/CRC exact proof and storage gates; no broad delete; measure unique DB/WAL/SHM and free bytes (B23 B25 B28).

### Acceptance tests

Execute tests assigned to `I-FINAL` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


## Integrated cross-feature acceptance inputs

```json
[
  {
    "id": "RC01-X01",
    "existing_refs": "W01; W05; V21-03; V21-09; F018–F020/F034/F036/F038–F041/F042–F044/F062/F063/F074/F078; P19/CRC",
    "input": "P22 SMALL/LARGE/REAL pinned source; A01/A02/A07/B04/B10 fixtures, saved disk and unsaved editor separately; change linked field and registry, then same-size/mtime source.",
    "oracle": "One shared capture per retained source/revision; exact authorized fields, navigation, Jinja and schema facts; qualified diagnostic result independent of heuristics; stale outputs discarded, exact changed consumer closure.",
    "evidence": "Neutral oracle, file digest and P05 branch/evidence, LSP ranges, AI projection, read/parse counts, W01/W05 latency/coverage.",
    "release_scope": "First diagnostics release: applicable diagnostic regression only; full shared feature routes later.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X02",
    "existing_refs": "W02; W03; B01; B30; RF-P04-A01/A02/A03; F011/F012/F063/F074",
    "input": "W02 LARGE+SMALL then LARGE+LARGE, W03 same-root aliases, incompatible remote/trust and third root; selected site A→B→A while old callbacks pending.",
    "oracle": "Compatible aliases share engine, incompatible contexts separated; one cold index, actual engine/process/lease limits, no stale site or foreign scope; no forced unowned stop.",
    "evidence": "Actual PIDs, lease/admission counts, epoch/root/site receipts, per-engine and host peak/settled RSS; three cold/warm rounds.",
    "release_scope": "Applicable existing diagnostic host topology independent; broader multi-root features require their own qualification.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X03",
    "existing_refs": "W04; G12; B04/B05; F063/F070/F077",
    "input": "REAL or generated LARGE metadata graph with cycles, high fan-out, static/dynamic targets, five inspector views; open/close, switch target before async reply.",
    "oracle": "Same schema identities and exact proven edges, unknown dynamic link explicit, no hidden live fetch/report execute, accessible native links and keyboard; stale graph never replaces new selection.",
    "evidence": "Independent edge/provenance oracle, actual browser/host accessibility, first page/full traversal; W04 5 warmups +100 requests.",
    "release_scope": "Full feature release only; no new Inspector requirement for diagnostics-only.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X04",
    "existing_refs": "W06; P20; CRC; R01; V21-07/V21-08; F074/F078",
    "input": "Existing W06 exact HTTP/stdio matrix and metadata-only barrier, 2 MiB boundary, slow client, cancel/expiry/delete; overlap CI and editor capture.",
    "oracle": "Preserve P20 validation session/typed cancellation and exact resource_limit; sessionless authenticated non-validation unchanged; worker until actual exit; no C27 effect/transport authority.",
    "evidence": "Actual transport bytes, request scopes, threads/worker count, lease lifecycle and timing; no mock-only transport claim.",
    "release_scope": "Diagnostic transport proof first; F074/F078 additive scope later.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X05",
    "existing_refs": "W07; G08/G09; B01–B04/B06/B07; F001–F016/F045–F048/F064/F071/F072/F075",
    "input": "Disposable pinned Bench/site; start owned test process, conflicting migrate/restore, cancel; wizard/scaffold protected path collision; switch active site before confirmation and after admission.",
    "oracle": "Explicit operation identity, authorization, no duplicate/queued destructive effect, no retarget, real exit and independently verified outcome; cancellation partial/indeterminate reconciled, no guessed rollback.",
    "evidence": "Exact argv/cwd, PID group, site and file before/after, independent backup/restore target proof, actual test selection and per-item receipts.",
    "release_scope": "Feature scope only; independent existing diagnostic actions/install/patch regressions remain in WP-05/06.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X06",
    "existing_refs": "W08; B15/B17; F065; G09/G11",
    "input": "Synthetic 100 MiB log append with UTF-8 split, rotation/truncate, denied permission, slow/hidden UI and split secret; correlation disabled then explicit opt-in.",
    "oracle": "Bounded chunk/ring, correct source/offset, sanitized output and no inferred correlation; release timers/fd/producer after actual exit, no full allocation.",
    "evidence": "Independent byte/offset and redaction oracle, RSS, ring/FD and owned process counts.",
    "release_scope": "Full log feature qualification only.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X07",
    "existing_refs": "W09; W10; P19/CRC; G02/G03/G11; V21-08",
    "input": "1,000 edit/close/restart cycles plus 1,000 view open/hide/close, site switch/cancel; LIMIT and two stores with SQLITE_BUSY/full disk/journal saturation.",
    "oracle": "No stale result or retired active proof, no blanket cache deletion or unowned process termination; exact storage caps and conditional field retention proof, actual resource release.",
    "evidence": "Raw RSS/native/process-tree, DB/WAL/SHM bytes, active proof counters, consumer receipts for all applicable CR-C-T01–24; ten-minute settled measurement.",
    "release_scope": "Existing diagnostic lifecycle/storage mandatory first; added views/live requests separate scope.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X08",
    "existing_refs": "G08/G10; B08/B09/B10; F066–F069/F074/F080",
    "input": "B08–B10 synthetic denied row/field, principal/site switch, partial metadata, redirect and expired confirmation, malicious source instructions; run only qualified disposable site scenarios.",
    "oracle": "No permission bypass or raw credential/source dump; SQL preview non-executing; notebook explicit effects; read-only diff, exact authorized endpoint once; AI untrusted text inert; independent scope and no silent replay.",
    "evidence": "Transport/DB access witness, denied markers absent, exact authorization receipt, no hidden writes/imports, query/request resource counts.",
    "release_scope": "Full live/AI workbench qualification only.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X09",
    "existing_refs": "V21-05/V21-06/V21-07; G06/G07/G15; WP-04/WP-05/WP-06; 55 actions; 988 allocations",
    "input": "Existing P18/P20 qualified provider fixtures, version/instance/ABA guard, wrong capability, stale prospective overlay and exact Fix All equivalence; independent scaffold B01–B06 where applicable.",
    "oracle": "Only current eligible intent, verified effect, no legacy direct edit, no widened provider or scope; manual document-only Fix All; unresolved VCP/CRC gates block affected capability.",
    "evidence": "Exact provider acceptance pairs, branch allocations and real host guard/negative effect proof; 988 allocations are traceability not tests.",
    "release_scope": "Mandatory applicable diagnostic action release; no requirement to ship all separate scaffolds.",
    "status": "NOT RUN"
  },
  {
    "id": "RC01-X10",
    "existing_refs": "V21-01–V21-11; P22-T01–T40; WP-07; DOC-01; G13/G14/G17",
    "input": "Pinned candidate package, collected P21/P22/CRC tests, actual supported host installation and same artifact for release, docs review per applicable scope; intentionally omit required evidence or alter artifact.",
    "oracle": "Required missing/failed evidence blocks; no automatic publish, no build substitution, no unsupported claim, no silent skip; F021 and affected unresolved gates remain explicit.",
    "evidence": "Actual collected node/fixture/command, environment/source/lock/VSIX hash, raw report, docs anchor and owner authorization.",
    "release_scope": "Mandatory for each claimed release; scope owner decision separate.",
    "status": "NOT RUN"
  }
]

```

## Documentation delivery and exclusion boundaries

| exclusion_id | excluded_scope | internal_tracking | user_documentation | retained_scope |
| --- | --- | --- | --- | --- |
| DX-01 | DocType builder and creation wizard | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F015/F041/F063/F016 |
| DX-02 | Customize Form, Custom Field, Property Setter editor | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F017/F063/F069/F033 |
| DX-03 | Client Script, Server Script and Print Format editors | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F042/F043/F044/F069/F016 |
| DX-04 | Workflow designer and permission manager | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F062/F063/F016/F041 |
| DX-05 | Report creation UI and live report runner | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F077/F016 |
| DX-06 | Translation record editor | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F079/F059/F060 |
| DX-07 | Workspace, Page, dashboard, list-view builders | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F015/F016/F062/F070 |
| DX-08 | Recorder/profiler dashboard | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F065/F016/F064 |
| DX-09 | Scheduler/job administration dashboard | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F009/F010/F065/F072 |
| DX-10 | Generic system console and Desk record browser | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F066/F067 |
| DX-11 | Link-filter GUI builder | native-desk-exclusions.csv; requirements tracker | Describe supported source-centric alternative and link to native Desk where useful; do not present excluded builder as a planned extension feature. | F020/F019 |

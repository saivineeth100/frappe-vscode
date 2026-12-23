# Plan 10 — Documentation Closure, Packaging & Final Release Gate

**Prerequisite:** Plans 06, 07, 08, and 09 · **SLAs:** All `SLA-1`–`SLA-8` · **Tracker:** [TRACKER.md](../TRACKER.md)
**References (read before release sign-off):** [Verification & release gates](../../developer-docs/verification-and-release.md) · [Packaging & platform matrix](../../developer-docs/release-procedure.md) · [Marketplace publishing](../../developer-docs/publish.md) · [Diagnostics testing & benchmarks](../../developer-docs/diagnostics/testing.md)

Reconcile 100% of user and contributor documentation against actual implemented behavior, build and verify the immutable `.vsix` package on qualified targets, and record final release evidence.

---

## Task 10.1 — Final Documentation Parity & Link Verification

**Authoritative Documentation Inventory (Single Source of Truth — Zero Retired Duplicates, Zero Ghost `requirements/` Paths):**

- **Root & Community:** `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, `AGENTS.md`, `.devcontainer/README.md`.
- **User Guide (`docs/`):**
  - Core: `docs/index.md`, `docs/getting-started.md`, `docs/features.md`, `docs/reference.md` (complete Commands & Settings reference), `docs/troubleshooting.md`.
  - Workflows: `docs/bench-and-sites.md`, `docs/editor-intelligence.md`, `docs/snippets-and-scaffolding.md`, `docs/templates.md`, `docs/explorer-and-doctype-inspector.md`, `docs/testing-debugging-and-logs.md`, `docs/live-site-workbench.md`, `docs/ai.md`, `docs/ci-validation.md`.
  - Diagnostics: `docs/diagnostics/README.md`, `docs/diagnostics/configuration.md`, `docs/diagnostics/quick-actions.md`, `docs/diagnostics/rules/*.md` (14 categories, 86 rules).
- **Contributor Docs (`developer-docs/`):**
  - Index & Architecture: `developer-docs/README.md`, `developer-docs/architecture.md`, `developer-docs/protocols.md`, `developer-docs/source-index.md`, `developer-docs/security.md`.
  - Domains: `developer-docs/bench-and-explorer.md`, `developer-docs/editor-intelligence.md`, `developer-docs/snippets-and-scaffolding.md`, `developer-docs/templates.md`, `developer-docs/testing-debugging-and-logs.md`, `developer-docs/live-site-workbench.md`, `developer-docs/ai.md`, `developer-docs/ci-validation.md`.
  - Diagnostics: `developer-docs/diagnostics/{README,architecture,configuration,validation,quick-actions,testing}.md`, `developer-docs/diagnostics/rules/*.md` (14 categories, 86 rules).
  - Dev, Registry & Release: `developer-docs/environment.md`, `developer-docs/dev.md`, `developer-docs/registry.md`, `developer-docs/registry-maintenance.md`, `developer-docs/verification-and-release.md`, `developer-docs/release-procedure.md`, `developer-docs/publish.md`.
- **Agent Skills (`skills/`):** `skills/frappe-workspace.instructions.md` and all 5 `skills/*/SKILL.md`.

**Verification Checks (automated script / CI):**
1. Zero broken relative file links or heading anchors across `README.md`, `docs/**`, `developer-docs/**`, and `implementation-plans/**`.
2. Every command, setting, view, notebook, semantic token type/modifier, and MCP tool/resource/prompt in `package.json` & `python/mcp_protocol.py` is documented in `docs/` and `developer-docs/`.
3. All 86 `FR-*` diagnostic rules and all 55 `frappe.fix.*` quick actions match implementation registries 1-to-1 (zero legacy `FRAPPE_*` codes).
4. `CHANGELOG.md` updated for the release version matching `package.json`.

---

## Task 10.2 — Integrated Packaging & Installed-VSIX Verification

**Commands & Checks:**
1. Clean build & bundle:
   ```bash
   npm ci && npm run lint && npm run typecheck && npm test && npm run package
   python -m pip install -t ./bundled/libs --no-cache-dir --implementation py --no-deps --upgrade -r ./python/requirements.txt
   python -m build.package_native   # stage verified tree-sitter wheels & manifest
   npm run vsce-package
   ```
2. Verify `npx vsce ls` includes `dist/extension.js`, `python/**`, `snippets/**`, `skills/**`, `bundled/libs/**`, `bundled/native/**`, and excludes `typescript/`, `python/tests/`, `docs/`, `developer-docs/`, `plans/`, `implementation-plans/`, `.devcontainer/`, `node_modules/`, and `*.dist-info`.
3. Install the built `frappe-vscode.vsix` into an isolated VS Code test host and run all 6 domain Extension Host suites (`typescript/test/host/{diagnostics,bench,editor,inspector,workbench,ai}.test.ts`) + `python/validate_ci.py` smoke test.
4. Record exact verified OS/Python ABI cells (`linux-x64`, `win32-x64`, `darwin-arm64`, etc.); any unverified OS/ABI cell stays explicitly marked unverified in release notes.

---

## Task 10.3 — Final Performance, Security & Release Sign-Off

1. Confirm all 8 SLAs (`SLA-1` through `SLA-8` in [shared-engineering.md](../contracts/shared-engineering.md#5-system-slas-8-measurable-budgets)) are measured and green on the pinned reference profile.
2. Confirm full Python suite (`pytest python/tests`), full TypeScript suite (`npm test`), and Semgrep differential parity checks (`plans/test-inputs/upstream/`) pass.
3. Update [TRACKER.md](../TRACKER.md) to 100% verified status.
4. Follow [developer-docs/publish.md](../../developer-docs/publish.md) and [developer-docs/release-procedure.md](../../developer-docs/release-procedure.md) for tag-triggered release (`.github/workflows/release.yml` on `tag-X.Y.Z` / `tag-X.Y.Z-beta`) only upon explicit owner approval.

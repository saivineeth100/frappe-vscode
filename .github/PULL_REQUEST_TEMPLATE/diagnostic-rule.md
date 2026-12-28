## What rule or quick fix changed?

<!-- Describe the user-visible behavior and link the relevant issue (Fixes #...). -->

- **Rule / action ID(s):** <!-- e.g. FR-DT-002, frappe.fix.replace-field -->
- **Category & default:** <!-- e.g. DocTypes and fields (FR-DT), On / Opt-in -->
- **Evidence / reference:** <!-- Supporting Frappe docs, Frappe/ERPNext source (version-pinned), upstream Semgrep rule ID, or maintainer discussion -->

## Contract & scope checklist

- [ ] Registered in its own category module (`rules/<category>.py`) with no cross-layer or `C04 ↔ C05` imports.
- [ ] Static analysis only — does not `import frappe` or execute workspace code.
- [ ] Canonical `FR-*` / `frappe.fix.*` IDs preserved (no retired aliases reintroduced).
- [ ] Quick fix safety reviewed: multi-file or risky edits use `needsConfirmation` Refactor Preview; `Fix All` eligibility unchanged unless explicitly approved.
- [ ] Stable lowercase HTML anchors (`<a id="fr-..."></a>`) added/preserved for diagnostic help links.

## Tests & documentation parity

- [ ] Per-category fixture updated with positive, negative, edge, and regression cases.
- [ ] User docs updated (`docs/diagnostics/README.md`, `rules/<category>.md`, `quick-actions.md`, or `configuration.md` as applicable).
- [ ] Contributor docs updated (`developer-docs/diagnostics/README.md`, `rules/<category>.md`, `quick-actions.md`, or `configuration.md` as applicable).

## Verification

<!-- Give the actual commands, environment, and results. Mark unrun checks NOT RUN with a reason; never mark unchecked behavior as passed. -->

- [ ] `python -m nox -s lint` (or note exact checks run)
- [ ] `python -m nox -s tests` (or targeted unit tests run)
- [ ] Diff reviewed for unrelated files, secrets, and generated artifacts.

## Screenshots / notes

<!-- Include diagnostic hover/quick-fix preview screenshots, known limitations, or checks still pending. -->

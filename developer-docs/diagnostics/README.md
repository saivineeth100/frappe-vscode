# Diagnostics reference

Each canonical rule is configured once; individual detection branches may apply to different source types. The extension uses static analysis, not execution of Frappe or arbitrary application code.

## Getting started

- [Architecture and shared analysis](architecture.md)
- [Validation, caching and lifecycle](validation.md)
- [Testing, performance and packaging](testing.md)
- [Configuration, severity and suppression](configuration.md)
- [Quick actions and reviewed fixes](quick-actions.md)
- [DocType and field diagnostics](rules/doctype.md)
- [Hook diagnostics](rules/hooks.md)
- [API and callable diagnostics](rules/api.md)
- [Transaction diagnostics](rules/transactions.md)
- [Performance diagnostics](rules/performance.md)
- [Patch diagnostics](rules/patches.md)
- [Fixture diagnostics](rules/fixtures.md)
- [Code-quality diagnostics](rules/quality.md)
- [Frappe correctness diagnostics](rules/correctness.md)
- [Security diagnostics](rules/security.md)
- [Translation diagnostics](rules/translations.md)
- [Report diagnostics](rules/reports.md)
- [UX diagnostics](rules/ux.md)
- [System diagnostics](rules/system.md)
- [Developer guide](../dev.md) and [registry guide](../registry.md)

## Rule categories

The catalogue contains 86 rules across 14 categories. All 14 public rule guides are linked. Availability depends on the installed version.

| Category | Rules | Branches | Public reference |
|---|---:|---:|---|
| System | 2 | 5 | [Guide](rules/system.md) |
| Doctype And Fields | 7 | 17 | [Guide](rules/doctype.md) |
| Hooks | 16 | 19 | [Guide](rules/hooks.md) |
| Api | 7 | 13 | [Guide](rules/api.md) |
| Transactions | 4 | 7 | [Guide](rules/transactions.md) |
| Performance | 1 | 1 | [Guide](rules/performance.md) |
| Patches | 4 | 5 | [Guide](rules/patches.md) |
| Fixtures | 1 | 1 | [Guide](rules/fixtures.md) |
| Quality | 6 | 6 | [Guide](rules/quality.md) |
| Correctness | 12 | 12 | [Guide](rules/correctness.md) |
| Security | 15 | 17 | [Guide](rules/security.md) |
| Translations | 7 | 18 | [Guide](rules/translations.md) |
| Reports | 2 | 2 | [Guide](rules/reports.md) |
| Ux | 2 | 4 | [Guide](rules/ux.md) |

## Rule links

Each documented rule uses a Markdown heading containing only its canonical ID, for example `## FR-DT-001`, producing the stable fragment `rules/doctype.md#fr-dt-001`. The descriptive title is displayed immediately beneath the heading. No raw HTML anchors are needed. These are the intended permanent destinations for the VS Code diagnostic help links.

## Coding-standard references

Recommendations and Before/After examples must identify the specific supporting Frappe documentation, upstream Semgrep rule (exact rule ID), Frappe/ERPNext source, or maintainer discussion. Prefer version-pinned evidence where the behavior depends on a release. Explain how the linked source supports the correction; do not present a detector match alone as proof of a bug or use a synthetic version fixture as a released API example.

Clearly identify extension-specific policies, source-derived guidance and project-specific application choices. If the evidence does not establish a safe replacement, provide review guidance rather than a speculative correction.

The rule guides distinguish source-backed guidance from synthetic examples and review-only findings. In particular, synthetic API version fixtures, social-login hook signatures and version-specific permission forwarding are not treated as verified released behavior. The `override-doctype-class` selector uses the pinned upstream snapshot; runtime and framework compatibility require separate qualification.

## Related documentation

- [Extension README](../../README.md)
- [Support](../../SUPPORT.md)
- [Publishing guide](../publish.md)

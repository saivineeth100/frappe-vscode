# Contributing to Frappe VS Code

To work on the extension itself, start with the [contributor documentation](developer-docs/README.md), [development environment](developer-docs/environment.md) and [verification and release guide](developer-docs/verification-and-release.md).

- Keep changes focused and reuse the shared services. Preserve current API contracts and canonical diagnostic identifiers; do not reintroduce retired aliases.
- Include positive, negative, edge and regression tests and update affected guides.
- Run the shared local/CI verification runner before opening a PR (`python -m nox -s setup`, `python -m nox -s lint`, `python -m nox -s tests`, and `python -m nox -s e2e` / `python -m nox -s e2e_docker -- --packaged` for E2E changes) - see [developer-docs/dev.md](developer-docs/dev.md#11-linting-and-formatting).
- Review the actual Git diff and include test evidence with the pull request. For diagnostic rule or quick-fix changes, use the [diagnostic rule PR template](.github/PULL_REQUEST_TEMPLATE/diagnostic-rule.md) (in GitHub, append `?template=diagnostic-rule.md` to the PR URL).
- Use the [support guide](SUPPORT.md) and report problems with a small, sanitized reproduction.
- Report security issues privately using [SECURITY.md](SECURITY.md).

## Documentation

`docs/` contains application-developer and user guides. `developer-docs/` contains extension architecture, protocol, diagnostic and contributor references. Keep both current; include actual version and platform limitations. Verify Markdown links, Mermaid diagrams and packaging exclusions before publishing.

For diagnostic reports, include the canonical `FR-*` code, framework version, actual source and expected behavior. Never attach credentials, production records or private source without authorization.

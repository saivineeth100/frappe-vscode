# Contributing to Frappe VS Code

To work on the extension itself, start with the [contributor documentation](developer-docs/README.md), [development environment](developer-docs/environment.md) and [verification and release guide](developer-docs/verification-and-release.md).

- Keep changes focused and reuse the shared services. Preserve current API contracts and canonical diagnostic identifiers; do not reintroduce retired aliases.
- Include positive, negative, edge and regression tests and update affected guides.
- Review the actual Git diff and include test evidence with the pull request.
- Use the [support guide](SUPPORT.md) and report problems with a small, sanitized reproduction.
- Report security issues privately using [SECURITY.md](SECURITY.md).

## Documentation

`docs/` contains application-developer and user guides. `developer-docs/` contains extension architecture, protocol, diagnostic and contributor references. Keep both current; include actual version and platform limitations. Verify Markdown links, Mermaid diagrams and packaging exclusions before publishing.

For diagnostic reports, include the canonical `FR-*` code, framework version, actual source and expected behavior. Never attach credentials, production records or private source without authorization.

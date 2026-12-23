# Contributor documentation

> These pages describe the extension architecture and technical contracts. Confirm version, interpreter and host support using the installed-build tests before publication.

This reference is for maintainers of Frappe VS Code. For using the extension to build Frappe applications, see the [user guide](../docs/index.md).

## Architecture

- [Implementation plan & roadmap](../implementation-plans/IMPLEMENTATION-PLAN.md) · [Agent coding rules](../AGENTS.md)
- [Whole-product architecture](architecture.md)
- [Protocols and schemas](protocols.md)
- [Source index and parsers](source-index.md)
- [Security and authorization](security.md)

## Feature development

- [Bench and Explorer](bench-and-explorer.md)
- [Editor intelligence](editor-intelligence.md)
- [Snippets and scaffolding](snippets-and-scaffolding.md)
- [Jinja templates](templates.md)
- [Testing, debugging and logs](testing-debugging-and-logs.md)
- [Live-site workbench](live-site-workbench.md)
- [AI and MCP](ai.md)

## Diagnostics

- [Rule catalogue](diagnostics/README.md)
- [Diagnostic architecture](diagnostics/architecture.md)
- [Configuration](diagnostics/configuration.md)
- [Validation and caching](diagnostics/validation.md)
- [Quick actions](diagnostics/quick-actions.md)
- [Diagnostic testing and packaging](diagnostics/testing.md)

## Development and release

- [Development environment](environment.md)
- [Repository development reference](dev.md)
- [API registry](registry.md) and [registry maintenance](registry-maintenance.md)
- [Headless CI implementation reference](ci-validation.md)
- [Verification and release](verification-and-release.md)
- [Packaging and publication procedure](release-procedure.md)
- [Publication reference](publish.md)

Keep canonical diagnostic identifiers, API contracts and source compatibility intact. Verify changes with the applicable tests and installed-host checks before release.

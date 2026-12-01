# Change Log

All notable changes to the `frappe-vscode` extension are documented here.

## Unreleased

### Changed
- Raised minimum supported VS Code version to `^1.101.0` (Node 22 runtime) and minimum Python interpreter to `3.11` to support Frappe v15 (`3.11–3.14`) and Frappe v16 (`3.14`).
- Upgraded `vscode-languageclient` (`^12.0.0`), `@vscode/python-extension` (`^1.0.6`), `fs-extra` (`^11.4.1`), `typescript` (`~6.0.3`), `eslint` (`^10.16.0` flat config), `typescript-eslint` (`^8.74.0`), `@vscode/vsce` (`^4.1.1`), `webpack` / `webpack-cli`, and `prettier`.
- Upgraded bundled Python language-server stack to `pygls` `3.0.0` with `lsprotocol` `2025.0.0` (migrated from pygls 1.x APIs).
- Switched VS Code Python debug launch configurations to `debugpy`.

### Added
- `frappe-vscode.benchPath` setting to point directly at a Frappe Bench directory instead of relying solely on `bench find`.
- Frappe v16 Dev Container setup (`.devcontainer/`) with MariaDB 11.8, Redis, and configurable `FRAPPE_BRANCH`.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) for linting, typechecking, webpack bundling, Python bundle checks, and VSIX packaging.
- Expanded developer, build, packaging, publishing, and dependency maintenance documentation in `docs/dev.md`.

## 0.0.2

- Initial preview releases and Query Builder / Report tree-view support. See [GitHub Releases](https://github.com/saivineeth100/frappe-vscode/releases) for historical release notes.

# Frappe Framework Support for VS Code - Developer Guide

This guide covers architecture, environment setup, building, debugging, testing, packaging, publishing to the Visual Studio Marketplace, and maintaining dependencies for `frappe-vscode`.

---

**In this guide**

- [1. Architecture](#1-architecture)
- [2. Repository Layout](#2-repository-layout)
- [3. Supported Versions](#3-supported-versions)
- [4. Prerequisites](#4-prerequisites)
- [5. Development Environment Setup](#5-development-environment-setup)
- [6. Installing Dependencies](#6-installing-dependencies)
- [7. Building](#7-building)
- [8. Running and Debugging](#8-running-and-debugging)
- [9. Extension Settings Reference](#9-extension-settings-reference)
- [10. Logging and Diagnostics](#10-logging-and-diagnostics)
- [16. Continuous Integration](#16-continuous-integration)
- [17. Troubleshooting](#17-troubleshooting)
- [Related documentation](#related-documentation)


## 1. Architecture

The extension has two runtime parts communicating over JSON-RPC / Language Server Protocol (stdio):

```mermaid
flowchart LR
    A["VS Code Extension Host<br/>(TypeScript → dist/extension.js)"] -- "vscode-languageclient (stdio)" --> B["python/lsp_server.py<br/>(pygls 3.0.0)"]
    B -- "static source / metadata analysis" --> C["Frappe Bench workspace<br/>(apps, sites, metadata)"]
    B -- "sys.path" --> D["bundled/libs/<br/>(pygls, lsprotocol, attrs, cattrs, packaging)"]
```

- **TypeScript client (`typescript/src/`)**: Activates on Python/JS files and Frappe bench markers, locates the Frappe Bench (`frappe-vscode.benchPath`, upward directory walk, `bench find`, or single-app fallback), resolves the Python interpreter via `ms-python.python` (or `frappe-vscode.interpreter`), starts the language server, registers the embedded MCP server (`McpServerDefinitionProvider`), and renders the native **Frappe Explorer** TreeView (`frappe_explorer`).
- **Python language server (`python/`)**: Runs `lsp_server.py` atop headless `frappe_engine/` (pure-Python static parsing via `parso`, SQLite WAL cache, and zero runtime `import frappe`) and hosts the localhost Streamable HTTP MCP server (`mcp_server.py`). Pure-Python dependencies live in `bundled/libs/`.

---

### Diagnostics architecture

The diagram above describes the existing extension. The diagnostics retains the shared engine and transports, with one headless validation service, request-local facts and explicit policy, cache and action boundaries. See the [permanent architecture reference](diagnostics/architecture.md) for the planned component ownership, source analysis and transport boundaries, and the [diagnostics reference](diagnostics/README.md) for user-facing behavior.

---

## 2. Repository Layout

| Path | Purpose |
| --- | --- |
| `typescript/src/` | TypeScript extension host code (`extension.ts`, `tree_view_helper.ts`, `commands/`, `common/`, `models/`, `views/`) |
| `typescript/tsconfig.json` / `typescript/eslint.config.mjs` | Strict TypeScript and ESLint 10 flat configuration |
| `python/` | Python LSP server (`lsp_server.py`, `_debug_server.py`, `frappe_engine/`, `frappe_vscode/`, `lsp_common/`) |
| `python/frappe_engine/registry/` | Modular version-aware API, hooks, and lifecycle registry (see [registry.md](registry.md)) |
| `python/tests/` | Python test suite (`pytest` / `unittest`) |
| `python/pyproject.toml` | Python tooling config (`black`, `isort`, `pytest`) |
| `python/requirements.in` / `python/requirements.txt` | Top-level and pinned runtime Python dependencies bundled into `bundled/libs/` |
| `python/requirements-dev.txt` | Python dev tooling (`nox`, `pip-tools`) |
| `bundled/libs/` | Git-ignored directory populated with pure-Python runtime deps for the VSIX bundle |
| `dist/` | Git-ignored webpack output (`dist/extension.js` + source maps) |
| `runtime.txt` | Default Python version (`python-3.14.10`) for Frappe v16 / Dev Container |
| `package.json` / `package-lock.json` | Extension manifest, settings schema, npm scripts, and Node dependencies |
| `tsconfig.json` / `webpack.config.js` | Root TypeScript config (extends `typescript/tsconfig.json`) and webpack 5 bundle configuration |
| `noxfile.py` | Shared local and CI task runner (`setup`, `lint`, `tests`, `e2e`, `build_package`, `update_packages`) |
| `.devcontainer/` | Docker Compose + Dev Container provisioning Frappe v16 (or v15), MariaDB 11.8, and Redis |
| `.github/workflows/ci.yml` | GitHub Actions CI running `noxfile.py` sessions on Python 3.11 (lint, tests, E2E, VSIX artifact) |
| `.vscodeignore` | Files excluded when packaging the `.vsix` |

---

## 3. Supported Versions

| Component | Supported Version | Notes |
| --- | --- | --- |
| **VS Code** | `^1.109.0` | Declared minimum; actual host API and declaration compatibility must be verified |
| **Node.js** | `22.x` | `.nvmrc` pins `22`; `@vscode/vsce` v4 requires Node `>=22` |
| **Python (Bench & Server)** | `3.11` – `3.14` | Matches `pygls` 3.0.0 (`>=3.11`) |
| **Frappe Framework** | **v15** (`>=3.11,<3.15`) & **v16** (`>=3.14,<3.15`) | Candidate framework families; exact release/commit and dispatch qualification required |
| **Required VS Code Extension** | `ms-python.python` | Declared in `extensionDependencies` |
| **Recommended for Debugging** | `ms-python.debugpy` | Used by `Debug Extension and Python` and `Python Attach` |

---

## 4. Prerequisites

- **Node.js 22+** and **npm** (use `nvm use` with `.nvmrc` if available)
- **Python 3.11 – 3.14** with `pip`
- **Git**
- **VS Code** with `ms-python.python` and `ms-python.debugpy` (plus `dbaeumer.vscode-eslint` and `esbenp.prettier-vscode` for contributors)
- Either:
  - **Docker Desktop** + **Dev Containers** extension (`ms-vscode-remote.remote-containers`), **or**
  - A local/WSL **Frappe Bench** (`bench` CLI on `PATH`, or configured via `frappe-vscode.benchPath`)

---

## 5. Development Environment Setup

### Option A: Dev Container (Recommended on Windows / macOS)

The Dev Container runs the extension from this checkout alongside a Dockerized Frappe Bench, MariaDB 11.8, and Redis. The Bench lives in a Docker volume at `/home/frappe/bench-data/frappe-bench` (separate from the workspace mount to avoid bind-mount filesystem issues).

1. Install Docker Desktop and the VS Code **Dev Containers** extension.
2. *(Windows without WSLg)* Add to VS Code **User** settings:

   ```json
   "dev.containers.mountWaylandSocket": false
   ```

3. *(Optional, to test Frappe v15 instead of v16)* Set `FRAPPE_BRANCH=version-15` in the `frappe` service environment inside [docker-compose.yml](https://github.com/saivineeth100/frappe-vscode/blob/main/.devcontainer/docker-compose.yml) before building. By default, [setup-bench.sh](https://github.com/saivineeth100/frappe-vscode/blob/main/.devcontainer/setup-bench.sh) initializes `version-16`.
4. Open this repository in VS Code and run **Dev Containers: Rebuild and Reopen in Container**.

The `postCreateCommand` automatically:
- Runs `npm ci`
- Installs `requirements-dev.txt` (`nox`, `pip-tools`)
- Installs `requirements.txt` into `bundled/libs/`
- Provisions the Frappe Bench and site `frappe-vscode.localhost` (admin password: `admin`)

#### Monitoring provisioning & creating a test app

Open **View: Output → Dev Containers** to watch `postCreateCommand`. Inside the container terminal:

```bash
tail -f /home/frappe/bench-data/frappe-bench/logs/bench.log
```

Once provisioning finishes, create a sample app to test completions and the TreeView:

```bash
cd /home/frappe/bench-data/frappe-bench
bench new-app demo_app
bench --site frappe-vscode.localhost install-app demo_app
bench start
```

Open the forwarded port `8000`, create a Module and DocType in Desk under `demo_app`, and open a Python file in the app inside the Extension Development Host.

### Option B: Local / WSL Bench

1. Clone the repository and install dependencies (see [Section 6](#6-installing-dependencies)).
2. Open the repo (or a workspace containing your bench/app) in VS Code.
3. If `bench find` does not locate your bench from the workspace root, configure `.vscode/settings.json`:

   ```json
   {
     "frappe-vscode.benchPath": "/path/to/your/frappe-bench",
     "frappe-vscode.interpreter": ["/path/to/your/frappe-bench/env/bin/python"]
   }
   ```

---

## 6. Installing Dependencies

### Node dependencies

```bash
npm ci
```

*(Use `npm install` only when intentionally updating `package-lock.json` after editing `package.json`.)*

### Bundled Python dependencies (`bundled/libs/`)

The VSIX packages pure-Python libraries from `bundled/libs/` so the language server has zero external Python requirements beyond `frappe` in the bench.

Install directly with `pip`:

```bash
python -m pip install --disable-pip-version-check \
  -t ./bundled/libs \
  --no-cache-dir \
  --implementation py \
  --no-deps \
  --upgrade \
  -r ./python/requirements.txt
```

Or install **both** Node (`npm ci`) and Python bundled/native dependencies in one step via Nox (populates `node_modules/`, `bundled/libs/`, stages pinned native `tree-sitter` wheels into `bundled/native/`, and smoke-tests native resolution without mutating lockfiles):

```bash
python -m pip install -r python/requirements-dev.txt
python -m nox -s setup
# Or run setup + lint + tests together:
python -m nox
```

> [!NOTE]
> If you get `ModuleNotFoundError: No module named 'lsprotocol'` or `'pygls'` when launching the extension, `bundled/libs/` has not been populated yet-run the `pip install -t ./bundled/libs ...` command above.

---

## 7. Building

All build scripts are defined in [package.json](https://github.com/saivineeth100/frappe-vscode/blob/main/package.json):

| Command | Action | Output |
| --- | --- | --- |
| `npm run compile` | Development webpack build | `dist/extension.js` + `.map` |
| `npm run watch` | Incremental webpack watch (also default VS Code build task via `Ctrl+Shift+B`) | `dist/extension.js` |
| `npm run package` | Production minified webpack build (`--mode production --devtool source-map`) | `dist/extension.js` + `.map` |
| `npm run typecheck` | Strict TypeScript type checking (`tsc -p . --noEmit`) | Errors only (no emit) |

Run a full local build check:

```bash
npm run lint
npm run typecheck
npm run package
```

---

## 8. Running and Debugging

Launch configurations are defined in .vscode/launch.json:

1. **`Debug Extension and Python`** *(recommended)*:
   - Starts `npm: watch` (`webpack --watch`), launches the Extension Development Host with `USE_DEBUGPY=True`, and attaches `debugpy` on `127.0.0.1:5678` to `python/_debug_server.py`.
   - Set breakpoints in both `typescript/src/**/*.ts` and `python/**/*.py`.
   - When stopping, ensure both the Extension Host and Python debug sessions terminate (`stopAll: true` is configured, or click Stop on both if one lingers).
2. **`Debug Extension Only`**:
   - Launches only the TypeScript extension host without attaching Python `debugpy`.
3. **`Python Attach`**:
   - Attaches `debugpy` to an already-running `lsp_server.py` process via process picker.

---

## 9. Extension Settings Reference

| Setting | Type | Default | Scope | Description |
| --- | --- | --- | --- | --- |
| `frappe-vscode.benchPath` | `string` | `""` | `resource` | Absolute path to the Frappe Bench. When empty, the extension runs `bench find`. |
| `frappe-vscode.benchExecutable` | `string` | `""` | `resource` | Optional path to the `bench` CLI executable used by Test Explorer and bench task commands. |
| `frappe-vscode.frappeVersion` | `string` | `"auto"` | `resource` | Target Frappe Framework version for the API & hooks registry (`"auto"`, `"16"`, `"15"`, etc.). When `"auto"`, detects from the installed `frappe` app. |
| `frappe-vscode.interpreter` | `string[]` | `[]` | `resource` | Path (and optional args) to the Python executable used to run `lsp_server.py`. Overrides `ms-python.python`. |
| `frappe-vscode.importStrategy` | `"useBundled" \| "fromEnvironment"` | `"useBundled"` | `window` | Whether to load `pygls`/`lsprotocol` from `bundled/libs` first (`useBundled`) or prefer packages installed in the Python environment (`fromEnvironment`). |
| `frappe-vscode.path` | `string[]` | `[]` | `resource` | Path to a custom `frappe-vscode` executable instead of running via Python. |
| `frappe-vscode.args` | `string[]` | `[]` | `resource` | Extra CLI arguments passed to the language server. |
| `frappe-vscode.showNotifications` | `"off" \| "onError" \| "onWarning" \| "always"` | `"off"` | `machine` | Controls popup notifications emitted by the language server. |
| `frappe-vscode.mcp.enabled` | `boolean` | `true` | `window` | Start the embedded localhost Frappe MCP server and register it with VS Code AI tools. |
| `frappe-vscode.mcp.allowBenchExecution` | `boolean` | `false` | `resource` | Opt-in to allowlisted local bench execution MCP tools (`run_frappe_tests`, `inspect_live_customizations`). |
| `frappe-vscode.lsp.disabledApps` | `string[]` | `[]` | `window` | Apps with Frappe editor features disabled in this workspace. |
| `frappe-vscode.lsp.disabledAppsBySite` | `object` | `{}` | `window` | Additional apps with Frappe editor features disabled per site. |
| `frappe-vscode.semanticHighlighting.enabled` | `boolean` | `true` | `window` | Enable Frappe semantic tokens layered on top of Pylance (Python) and JavaScript highlighting. |
| `frappe-vscode.semanticHighlighting.mode` | `"auto" \| "frappeOnly" \| "off"` | `"auto"` | `window` | Controls how Frappe semantic tokens coexist with upstream language servers. |

See [Commands and settings reference](../docs/reference.md) for the complete command and diagnostic setting catalog.

---

## 10. Logging and Diagnostics

- Open **View → Output** and select **`Frappe Framework Support for VS Code`** from the channel dropdown, or run **Frappe: Show Logs** (`frappe-vscode.showLogs`).
- Run **Frappe: Restart Language Server** (`frappe-vscode.restart`) to cleanly drain and restart the Python engine session.
- Run **`Developer: Set Log Level...`** from the Command Palette and choose **`Frappe Framework Support for VS Code`** (e.g., `Trace` or `Debug`) to enable verbose LSP trace messages between client and server.

---

## 11. Linting and Formatting

### TypeScript & YAML

```bash
npm run lint          # ESLint 10 (typescript/eslint.config.mjs) on typescript/src/**/*.ts
npm run format-check  # Prettier check on typescript/src/**/*.ts and .github/**/*.yml
```

### Full Lint, Typecheck & Parity Gate (via Nox)

```bash
python -m nox -s lint
```

Runs `npm run lint`, `npm run typecheck`, `npm run format-check`, `python -m compileall -q python`, `build/verify_package.py`, and `build/verify_docs.py`.

---

## 12. Testing

Tests are organized by feature across Python (`python/tests/<feature>/`), TypeScript unit tests (`typescript/test/<feature>/`), and real VS Code Extension Host E2E tests (`typescript/test/e2e/suite/<feature>/`):

| Suite | Feature Folders | Runner |
| --- | --- | --- |
| **Python unit & protocol** | `architecture/`, `storage/`, `parsers/`, `diagnostics/`, `editor/`, `explorer/`, `lsp/`, `mcp/`, `live_workbench/`, `ci/` | `python -m unittest discover -s python/tests -p "test_*.py"` or `pytest python/tests` |
| **TypeScript unit** | `bench/`, `security/`, `diagnostics/`, `editor/`, `explorer/`, `testing/`, `logs/`, `workbench/`, `ai/` | `npm test` (`typescript/test/run_unit_tests.mjs`) |
| **Real Extension Host E2E** | `lifecycle/`, `editor/`, `diagnostics/`, `storage/`, `explorer/`, `bench/`, `testing/`, `workbench/`, `ai/` | `python -m nox -s e2e` (inside `.devcontainer`) or `python -m nox -s e2e_docker` (from host) |

Run the TypeScript unit tests, bundled Python import checks, and Python test suite via Nox (the same entrypoints used in CI):

```bash
python -m nox -s tests
```

Run the real VS Code Extension Host E2E suite against the `.devcontainer` Frappe Bench (real Frappe, MariaDB, Redis, `bench` CLI, and `bench serve` — no dummy bench fixtures):

```bash
# Inside the attached Dev Container (recommended):
python -m nox -s e2e

# Target a single E2E feature suite during local iteration:
FRAPPE_E2E_GREP="Diagnostics" xvfb-run -a npm run test:e2e

# Or run from a host machine outside the Dev Container via Docker Compose:
python -m nox -s e2e_docker
```

Or run the Python test suite directly:

```bash
python -m compileall -q python
PYTHONPATH="python:bundled/libs" python -m unittest discover -s python/tests -p "test_*.py" -v
# or via pytest:
pytest python/tests
```

Manual end-to-end verification in the Extension Development Host:
1. Confirm the **Frappe → Explorer** Activity Bar view populates installed apps, modules, DocTypes, and reports.
2. In a Python file inside a Frappe app, verify DocType autocomplete works for `frappe.get_list("...")` and `frappe.qb.DocType("...")`.

---

## 13. Packaging a VSIX

Use the [packaging and release procedure](release-procedure.md) for immutable pinned per-target staging, native wheel selection, manifests and exact installed-host verification. Build only in the qualified isolated Docker environment.

Preserve pure and native package metadata required by the manifest and verify loaded origins and grammar ABI on each required regular CPython minor. No universal VSIX, source-distribution fallback, floating dependency resolution or silent platform exclusion. Inspect the exact staged archive and test-install the same hash; local smoke checks are not a release certificate.

## 14. Publishing to the Visual Studio Marketplace

The publisher is `saivineeth` (`saivineeth.frappe-vscode`). Follow [publishing](publish.md) and the [release procedure](release-procedure.md). Regular CI (`ci.yml`) never publishes; only an explicit owner-approved `tag-*` release push matching `package.json` and passing all verification gates triggers `.github/workflows/release.yml`.

## 15. Updating Dependencies

### Dependency pinning rules (important!)

| Dependency | Pin / Constraint | Why |
| --- | --- | --- |
| `typescript` | `~6.0.3` (keep `<6.1.0`) | `typescript-eslint` v8 (`peer typescript >=4.8.4 <6.1.0`) and `ts-loader` v9 rely on the JS compiler API removed in TypeScript 7 (Go rewrite). Revisit only when both tools release TS 7 support. |
| `typescript-eslint` | `^8.74.0` | Pinned in `noxfile.py` alongside `typescript`. |
| `@types/vscode` | Compatible with `engines.vscode` (`^1.109.0`) | Guarantees you do not accidentally call VS Code APIs newer than the declared minimum version. |
| `@types/node` | `22.x` | Must match the Node.js version shipped inside the minimum supported VS Code (`1.109.0` uses Node 22). |
| `vscode-languageclient` | `^12.0.0` | Must stay compatible with `engines.vscode`. |
| `python/requirements.in` → `python/requirements.txt` | Lock on **Python 3.11** | All bundled deps must work across Python `3.11`–`3.14` (Frappe v15 and v16). Locking on the oldest supported Python ensures compatible versions are selected. |

### Updating npm dependencies

1. Check outdated packages:

   ```bash
   npm outdated
   ```

2. Update non-pinned packages safely, or edit `package.json` intentionally respecting the constraints above.
3. Regenerate the lockfile and verify:

   ```bash
   npm install
   npm run lint
   npm run typecheck
   npm run package
   ```

### Updating Python dependencies

1. Edit `python/requirements.in` (or `python/tests/requirements.in` for test deps).
2. Using a **Python 3.11** environment with `pip-tools`:

   ```bash
   python -m pip install -r python/requirements-dev.txt
   pip-compile --generate-hashes --resolver=backtracking --upgrade ./python/requirements.in
   ```

   *(Note: if installing in CI or a container without `--require-hashes`, `pip install -r python/requirements.txt` works with both hashed and unhashed lockfiles.)*

3. Reinstall `bundled/libs/` cleanly and verify imports:

   ```bash
   rm -rf bundled/libs
   python -m pip install -t ./bundled/libs --no-cache-dir --implementation py --no-deps --upgrade -r ./python/requirements.txt
   python -m compileall -q python
   ```

You can also run `nox --session update_packages` (which respects the `pinned` set in `noxfile.py`).

---

## 16. Continuous Integration

GitHub Actions (`.github/workflows/ci.yml`) runs on Python `3.11` (matching Frappe v15) on every push and pull request to `main` / `master`, delegating directly to `noxfile.py`:

1. Installs Node (`npm ci`) and Nox (`python -m pip install -r python/requirements-dev.txt`).
2. `python -m nox -s setup` - populates `bundled/libs/` from `python/requirements.txt`, stages pinned native `tree-sitter` wheels into `bundled/native/`, and smoke-tests native resolution.
3. `python -m nox -s lint` - runs `npm run lint`, `npm run typecheck`, `npm run format-check`, `python -m compileall -q python`, `build/verify_package.py`, and `build/verify_docs.py`.
4. `python -m nox -s tests` - runs `npm test`, verifies bundled Python imports, and runs `unittest discover` with `PYTHONPATH="python:bundled/libs"`.
5. `python -m nox -s e2e` - builds the production webpack bundle and runs the VS Code Extension Host E2E suite under `xvfb-run`.
6. `python -m nox -s build_package` - builds `frappe-vscode.vsix`, verifies archive integrity and required entries, and uploads it as a CI artifact without publishing.

---

## 17. Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'lsprotocol'` (or `'pygls'`) | `bundled/libs/` is empty or stale | Re-run `python -m pip install -t ./bundled/libs --implementation py --no-deps --upgrade -r ./python/requirements.txt` (or rebuild the Dev Container). |
| `Python version 3.x is not supported` in Output logs | Bench interpreter is older than Python 3.11 | Select an independently qualified interpreter on the owning host; no unqualified fallback. |
| Extension activates but **Frappe → Apps** view stays empty | `bench find` failed from workspace root | Set `"frappe-vscode.benchPath"` to the absolute path of your `frappe-bench` directory and run **Frappe: Restart Language Server**. |
| `npm ci` / `vsce` fails with Node engine error | Node `<22` active | Switch to Node 22+ (`nvm use` reads `.nvmrc`). |
| `git` reports `detected dubious ownership in repository` on Windows | Repo owned by another Windows account | Run `git config --global --add safe.directory <path-to-your-checkout>`. |

## Related documentation

- [Diagnostics reference](diagnostics/README.md)
- [Diagnostics testing, performance and packaging](diagnostics/testing.md) (verification and release gates)
- [Publishing](publish.md)
- [Dev Container setup](https://github.com/saivineeth100/frappe-vscode/blob/main/.devcontainer/README.md)

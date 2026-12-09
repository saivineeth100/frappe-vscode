# Frappe Framework Support for VS Code — Developer Guide

This guide covers architecture, environment setup, building, debugging, testing, packaging, publishing to the Visual Studio Marketplace, and maintaining dependencies for `frappe-vscode`.

---

## 1. Architecture

The extension has two runtime parts communicating over JSON-RPC / Language Server Protocol (stdio):

```mermaid
flowchart LR
    A["VS Code Extension Host<br/>(TypeScript → dist/extension.js)"] -- "vscode-languageclient (stdio)" --> B["python/lsp_server.py<br/>(pygls 3.0.0)"]
    B -- "import frappe" --> C["Bench Python env<br/>(frappe-bench/env/bin/python)"]
    B -- "sys.path" --> D["bundled/libs/<br/>(pygls, lsprotocol, attrs, cattrs, packaging)"]
```

- **TypeScript client (`typescript/src/`)**: Activates on Python/JS files and Frappe bench markers, locates the Frappe Bench (`frappe-vscode.benchPath`, upward directory walk, `bench find`, or single-app fallback), resolves the Python interpreter via `ms-python.python` (or `frappe-vscode.interpreter`), starts the language server, registers the embedded MCP server (`McpServerDefinitionProvider`), and renders the **Frappe → Apps** TreeView (`frappe_apps`).
- **Python language server (`python/`)**: Runs `lsp_server.py` atop headless `frappe_engine/` (pure-Python static parsing via `parso`, SQLite WAL cache, and zero runtime `import frappe`) and hosts the localhost Streamable HTTP MCP server (`mcp_server.py`). Pure-Python dependencies live in `bundled/libs/`.

---

## 2. Repository Layout

| Path | Purpose |
| --- | --- |
| `typescript/src/` | TypeScript extension host code (`extension.ts`, `tree_view_helper.ts`, `commands/`, `common/`, `models/`, `views/`) |
| `typescript/tsconfig.json` / `typescript/eslint.config.mjs` | Strict TypeScript and ESLint 10 flat configuration |
| `python/` | Python LSP server (`lsp_server.py`, `_debug_server.py`, `frappe_engine/`, `frappe_vscode/`, `lsp_common/`) |
| `python/frappe_engine/registry/` | Modular version-aware API, hooks, and lifecycle registry (see [docs/registry.md](registry.md)) |
| `python/tests/` | Python test suite (`pytest` / `unittest`) |
| `python/pyproject.toml` | Python tooling config (`black`, `isort`, `pytest`) |
| `python/requirements.in` / `python/requirements.txt` | Top-level and pinned runtime Python dependencies bundled into `bundled/libs/` |
| `python/requirements-dev.txt` | Python dev tooling (`nox`, `pip-tools`) |
| `bundled/libs/` | Git-ignored directory populated with pure-Python runtime deps for the VSIX bundle |
| `dist/` | Git-ignored webpack output (`dist/extension.js` + source maps) |
| `runtime.txt` | Default Python version (`python-3.14.10`) for Frappe v16 / Dev Container |
| `package.json` / `package-lock.json` | Extension manifest, settings schema, npm scripts, and Node dependencies |
| `tsconfig.json` / `webpack.config.js` | Root TypeScript config (extends `typescript/tsconfig.json`) and webpack 5 bundle configuration |
| `noxfile.py` | Python task runner (`setup`, `tests`, `lint`, `build_package`, `update_packages`) |
| `.devcontainer/` | Docker Compose + Dev Container provisioning Frappe v16 (or v15), MariaDB 11.8, and Redis |
| `.github/workflows/ci.yml` | GitHub Actions CI (lint, typecheck, webpack bundle, Python 3.11 & 3.14 bundle checks, VSIX artifact) |
| `.vscodeignore` | Files excluded when packaging the `.vsix` |

---

## 3. Supported Versions

| Component | Supported Version | Notes |
| --- | --- | --- |
| **VS Code** | `^1.109.0` | Matches `engines.vscode` and `@types/vscode` (`chatSkills`, `chatInstructions`, `mcpServerDefinitionProviders`) |
| **Node.js** | `22.x` or `24.x` | `.nvmrc` pins `22`; `@vscode/vsce` v4 requires Node `>=22` |
| **Python (Bench & Server)** | `3.11` – `3.14` | Matches `pygls` 3.0.0 (`>=3.11`) |
| **Frappe Framework** | **v15** (`>=3.11,<3.15`) & **v16** (`>=3.14,<3.15`) | Tested against Frappe `version-15` and `version-16` |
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

3. *(Optional, to test Frappe v15 instead of v16)* Set `FRAPPE_BRANCH=version-15` in the `frappe` service environment inside [docker-compose.yml](../.devcontainer/docker-compose.yml) before building. By default, [setup-bench.sh](../.devcontainer/setup-bench.sh) initializes `version-16`.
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

Or via Nox (which also runs `pip-compile` if `python/requirements.in` changed):

```bash
python -m pip install -r python/requirements-dev.txt
nox --session setup
```

> [!NOTE]
> If you get `ModuleNotFoundError: No module named 'lsprotocol'` or `'pygls'` when launching the extension, `bundled/libs/` has not been populated yet—run the `pip install -t ./bundled/libs ...` command above.

---

## 7. Building

All build scripts are defined in [package.json](../package.json):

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

Launch configurations are defined in [.vscode/launch.json](../.vscode/launch.json):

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
| `frappe-vscode.frappeVersion` | `string` | `"auto"` | `resource` | Target Frappe Framework version for the API & hooks registry (`"auto"`, `"16"`, `"15"`, etc.). When `"auto"`, detects from the installed `frappe` app. |
| `frappe-vscode.interpreter` | `string[]` | `[]` | `resource` | Path (and optional args) to the Python executable used to run `lsp_server.py`. Overrides `ms-python.python`. |
| `frappe-vscode.importStrategy` | `"useBundled" \| "fromEnvironment"` | `"useBundled"` | `window` | Whether to load `pygls`/`lsprotocol` from `bundled/libs` first (`useBundled`) or prefer packages installed in the Python environment (`fromEnvironment`). |
| `frappe-vscode.path` | `string[]` | `[]` | `resource` | Path to a custom `frappe-vscode` executable instead of running via Python. |
| `frappe-vscode.args` | `string[]` | `[]` | `resource` | Extra CLI arguments passed to the language server. |
| `frappe-vscode.showNotifications` | `"off" \| "onError" \| "onWarning" \| "always"` | `"off"` | `machine` | Controls popup notifications emitted by the language server. |

Commands:
- **`Frappe: Refresh Apps`** (`frappe-vscode.refreshApps`): Re-indexes Frappe apps, modules, DocTypes, and Reports on the running language server without restarting the Python process.
- **`Frappe: Restart Language Server`** (`frappe-vscode.restart`): Reloads configuration and restarts the language server process.
- **`Frappe: Find DocType`** (`frappe-vscode.findDocType`): Opens a QuickPick across all indexed DocTypes to jump directly to a DocType controller.
- **`Frappe: Open Python Controller`** / **`Open JSON Schema`** / **`Copy Name`**: TreeView item actions for DocTypes, Reports, and Fields.

---

## 10. Logging and Diagnostics

- Open **View → Output** and select **`Frappe Framework Support for VS Code`** from the channel dropdown.
- Run **`Developer: Set Log Level...`** from the Command Palette and choose **`Frappe Framework Support for VS Code`** (e.g., `Trace` or `Debug`) to enable verbose LSP trace messages between client and server.

---

## 11. Linting and Formatting

### TypeScript & YAML

```bash
npm run lint          # ESLint 10 (typescript/eslint.config.mjs) on typescript/src/**/*.ts
npm run format-check  # Prettier check on typescript/src/**/*.ts and .github/**/*.yml
```

### Python (via Nox)

```bash
nox --session lint
```

Runs `pylint`, `black --check`, `isort --check` on `python/`, `noxfile.py`, followed by `npm run lint`.

---

## 12. Testing

Run the Python unit, MCP, security, fuzz, and end-to-end LSP tests:

```bash
python -m compileall -q python
python -m unittest discover -s python/tests -p "test_*.py" -v
# or via pytest / nox:
pytest python/tests
nox --session tests
```

Manual end-to-end verification in the Extension Development Host:
1. Confirm the **Frappe → Apps** Activity Bar view populates installed apps, modules, DocTypes, and reports.
2. In a Python file inside a Frappe app, verify DocType autocomplete works for `frappe.get_list("...")` and `frappe.qb.DocType("...")`.

---

## 13. Packaging a VSIX

Packaging bundles `dist/extension.js`, `bundled/tool/`, `bundled/libs/`, `package.json`, `README.md`, `CHANGELOG.md`, and `LICENSE` into `frappe-vscode.vsix` (filtering out dev/docs files via [.vscodeignore](../.vscodeignore)).

### Local packaging

```bash
# 1. Ensure clean bundled/libs and production bundle
npm ci
python -m pip install -t ./bundled/libs --no-cache-dir --implementation py --no-deps --upgrade -r ./requirements.txt

# 2. Verify lint, typecheck, and build
npm run lint
npm run typecheck
npm run vsce-package   # runs vscode:prepublish -> npm run package, then creates frappe-vscode.vsix
```

Or run the full automated Nox packaging session:

```bash
nox --session build_package
```

### Inspecting & test-installing the VSIX

Always verify what files will ship before publishing:

```bash
npx vsce ls
```

Confirm that `dist/extension.js`, `python/**`, `skills/**`, and `bundled/libs/**` are present, and `typescript/`, `python/tests/`, `docs/`, `newplan/`, `.devcontainer/`, `node_modules/`, and `*.dist-info` are absent.

Test the built `.vsix` locally in VS Code:

```bash
code --install-extension frappe-vscode.vsix
```

---

## 14. Publishing to the Visual Studio Marketplace

The extension is published under publisher **`saivineeth`** (`saivineeth.frappe-vscode`).

### Authentication

> [!WARNING]
> **Azure DevOps Global PATs are being retired.** Microsoft begins enforcing retirement around December 1, 2026 and global PATs ("All accessible organizations") stop working completely on **January 27, 2027**. Do **not** create global PATs.

Choose one of the two supported authentication methods:

#### Method 1: Organization-scoped PAT (for local CLI publishing)

1. Sign in to your Azure DevOps organization (`https://dev.azure.com/{organization}`) associated with your Visual Studio Marketplace publisher.
2. Open **User settings → Personal access tokens → New Token**.
3. Under **Organization**, select your specific organization (not *All accessible organizations*).
4. Under **Scopes**, choose **Custom defined → Show all scopes → Marketplace → Manage**.
5. Copy the token and store it locally with `vsce` (or pass `--pat <token>` / `VSCE_PAT` env var):

   ```bash
   npx vsce verify-pat saivineeth -p <PAT>
   npx vsce login saivineeth
   ```

#### Method 2: Microsoft Entra ID (`--azure-credential`) (recommended for CI / Entra-backed orgs)

`vsce` v4 supports authenticating via `DefaultAzureCredential` (`--azure-credential`):

1. Add your Microsoft Entra ID user or managed identity as a member (Contributor) of publisher `saivineeth` in the Marketplace management portal.
2. Authenticate locally with `az login` (or Workload Identity Federation in CI) and publish with `--azure-credential`:

   ```bash
   npx vsce publish --azure-credential
   ```

### Publishing steps & release checklist

1. Ensure `main` is clean and CI passes (`.github/workflows/ci.yml`).
2. Update [CHANGELOG.md](../CHANGELOG.md) (move items from `Unreleased` to the new version heading).
3. Ensure `bundled/libs/` is freshly installed from `requirements.txt` (with no leftover stale packages):

   ```bash
   rm -rf bundled/libs && mkdir -p bundled/libs
   python -m pip install -t ./bundled/libs --no-cache-dir --implementation py --no-deps --upgrade -r ./requirements.txt
   ```

4. Publish (this automatically bumps `version` in `package.json`, runs `vscode:prepublish` → `npm run package`, packages, and uploads):

   ```bash
   # Choose patch (0.0.2 -> 0.0.3), minor (0.0.2 -> 0.1.0), or major:
   npx vsce publish patch
   ```

   For a pre-release build (notice `package.json` currently has `"preview": true`):

   ```bash
   npx vsce publish --pre-release patch
   ```

   Or package first and publish the exact `.vsix` you tested:

   ```bash
   npm run vsce-package
   npx vsce publish --packagePath frappe-vscode.vsix
   ```

5. Commit the bumped `package.json` / `package-lock.json` / `CHANGELOG.md`, tag the release, and push:

   ```bash
   git add package.json package-lock.json CHANGELOG.md
   git commit -m "chore: release v0.0.3"
   git tag v0.0.3
   git push origin main --tags
   ```

6. Create a GitHub Release for the tag and attach `frappe-vscode.vsix` for users who install manually (or in air-gapped environments).

---

## 15. Updating Dependencies

### Dependency pinning rules (important!)

| Dependency | Pin / Constraint | Why |
| --- | --- | --- |
| `typescript` | `~6.0.3` (keep `<6.1.0`) | `typescript-eslint` v8 (`peer typescript >=4.8.4 <6.1.0`) and `ts-loader` v9 rely on the JS compiler API removed in TypeScript 7 (Go rewrite). Revisit only when both tools release TS 7 support. |
| `typescript-eslint` | `^8.74.0` | Pinned in `noxfile.py` alongside `typescript`. |
| `@types/vscode` | Exact match to `engines.vscode` (`1.101.0`) | Guarantees you do not accidentally call VS Code APIs newer than the declared minimum version. |
| `@types/node` | `22.x` | Must match the Node.js version shipped inside the minimum supported VS Code (`1.101.0` uses Node 22). |
| `vscode-languageclient` | `^12.0.0` | Must stay compatible with `engines.vscode` (`12.0.0` requires VS Code `>=1.91.0`). |
| `requirements.in` → `requirements.txt` | Lock on **Python 3.11** | All bundled deps must work across Python `3.11`–`3.14` (Frappe v15 and v16). Locking on the oldest supported Python ensures compatible versions are selected. |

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

1. Edit `requirements.in` (or `src/test/python_tests/requirements.in` for test deps).
2. Using a **Python 3.11** environment with `pip-tools`:

   ```bash
   python -m pip install -r requirements-dev.txt
   pip-compile --generate-hashes --resolver=backtracking --upgrade ./requirements.in
   ```

   *(Note: if installing in CI or a container without `--require-hashes`, `pip install -r requirements.txt` works with both hashed and unhashed lockfiles.)*

3. Reinstall `bundled/libs/` cleanly and verify imports:

   ```bash
   rm -rf bundled/libs
   python -m pip install -t ./bundled/libs --no-cache-dir --implementation py --no-deps --upgrade -r ./requirements.txt
   python -m compileall -q bundled/tool
   ```

You can also run `nox --session update_packages` (which respects the `pinned` set in `noxfile.py`).

---

## 16. Continuous Integration

GitHub Actions (`.github/workflows/ci.yml`) runs on every push and pull request to `main` / `master`:

1. Sets up Node (from `.nvmrc`) and runs `npm ci`, `npm run lint`, `npm run typecheck`, `npm run package`.
2. Matrix-tests Python `3.11` and `3.14`: installs `requirements.txt` into `bundled/libs/`, compiles `bundled/tool/`, and smoke-tests importing `pygls`, `lsprotocol`, `cattrs`, `attrs`, and `packaging`.
3. Builds `frappe-vscode.vsix` via `npm run vsce-package` and uploads it as a workflow artifact (`frappe-vscode-vsix`).

---

## 17. Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'lsprotocol'` (or `'pygls'`) | `bundled/libs/` is empty or stale | Re-run `python -m pip install -t ./bundled/libs --implementation py --no-deps --upgrade -r ./requirements.txt` (or rebuild the Dev Container). |
| `Python version 3.x is not supported` in Output logs | Bench interpreter is older than Python 3.11 | Use a Frappe v15+ bench (Python 3.11–3.14) or point `frappe-vscode.interpreter` to a Python 3.11+ env. |
| Extension activates but **Frappe → Apps** view stays empty | `bench find` failed from workspace root | Set `"frappe-vscode.benchPath"` to the absolute path of your `frappe-bench` directory and run `Frappe: Restart Server`. |
| `npm ci` / `vsce` fails with Node engine error | Node `<22` active | Switch to Node 22+ (`nvm use` reads `.nvmrc`). |
| `git` reports `detected dubious ownership in repository` on Windows | Repo owned by `BUILTIN\Administrators` | Run `git config --global --add safe.directory D:/SourceCode/OpenSource/Frappe/frappe-vscode`. |

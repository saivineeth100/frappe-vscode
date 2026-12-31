# Frappe development environment

This Dev Container keeps the extension source in `/workspace/frappe-vscode` and
creates its Frappe Bench (default `version-16`; override with `FRAPPE_BRANCH=version-15`) at `/home/frappe/bench-data/frappe-bench` in a Docker-managed
volume. Keeping the Bench outside the host bind mount avoids filesystem
problems during Frappe installation.

## Isolated Python virtual environments

The Dev Container intentionally separates two Python virtual environments:

| Virtualenv | Location | Purpose |
| --- | --- | --- |
| **Extension dev & test venv** | `/workspace/frappe-vscode/.venv` (Docker volume `dev-venv`) | Runs `nox`, `pip-tools`, and `pytest` cleanly **without `frappe` installed** (matching CI static-analysis isolation). Auto-selected by VS Code via `python.defaultInterpreterPath` and placed first on `PATH`, while leaving host `.venv` untouched. |
| **Frappe Bench venv** | `/home/frappe/bench-data/frappe-bench/env` (Docker volume `frappe-bench`) | Owned by `bench` (`bench migrate`, `bench serve`, `bench run-tests`) and referenced by `frappe-vscode.interpreter` when the extension runs against the real bench. |

## Getting started

1. Start Docker Desktop.
2. In VS Code, choose **Dev Containers: Reopen in Container**.
3. Wait for `postCreateCommand` to finish (`bash .devcontainer/setup-dev-venv.sh && python -m nox -s setup && bash .devcontainer/setup-e2e-app.sh`). It bootstraps `.venv`, installs Node dependencies, populates `bundled/libs/` and `bundled/native/`, installs `pytest` into `.venv`, and provisions the real Frappe Bench, site (`frappe-vscode.localhost`, password `admin`), and `e2e_demo` app so both interactive debugging and E2E Play/Debug work out of the box.
4. Use **Run and Debug → Debug Extension and Python** (or **Debug E2E Tests (Extension Host)** for interactive E2E breakpoints). To start the Frappe web process manually from the container terminal:

   ```bash
   cd /home/frappe/bench-data/frappe-bench && bench start
   ```

The forwarded web port is `8000`. `frappe-vscode.benchPath` points the extension at `/home/frappe/bench-data/frappe-bench` because the extension source and Bench deliberately have separate roots. `task.allowAutomaticTasks` is enabled only in the container's Remote Settings so `watch: all` (`npm run watch` + `npm run watch:e2e`) auto-starts inside the Dev Container while staying off when opening the repo locally.

## Unified Nox commands inside the Dev Container

```bash
python -m nox -s setup                # Node deps + bundled/libs + bundled/native + pytest
python -m nox -s lint                 # ESLint, 4x tsc, Prettier, compileall, package/docs parity
python -m nox -s tests                # TypeScript unit tests + bundled import probe + pytest
python -m nox -s e2e                  # Debuggable dev E2E against the live bench (unminified + source maps)
python -m nox -s e2e -- Diagnostics   # Run a single E2E feature suite by Mocha grep
python -m nox -s e2e -- --packaged    # Build, verify, CLI-install & test the real .vsix archive
python -m nox -s build_package        # Build & verify frappe-vscode.vsix
```

From a host machine outside the Dev Container (and in GitHub Actions CI), run the exact same containerized E2E suite:

```bash
python -m nox -s e2e_docker                  # Dev E2E (keeps containers & volumes warm for fast re-runs)
python -m nox -s e2e_docker -- --packaged    # Packaged .vsix E2E (exact CI command)
python -m nox -s e2e_docker -- --teardown    # Optional: tear down containers & volumes after E2E
```

For full build, debugging, packaging, publishing, and dependency maintenance instructions, see [developer-docs/dev.md](../developer-docs/dev.md).

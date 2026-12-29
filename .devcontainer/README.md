# Frappe development environment

This Dev Container keeps the extension source in `/workspace/frappe-vscode` and
creates its Frappe Bench (default `version-16`; override with `FRAPPE_BRANCH=version-15`) at `/home/frappe/bench-data/frappe-bench` in a Docker-managed
volume. Keeping the Bench outside the Windows bind mount avoids filesystem
problems during Frappe installation.

1. Start Docker Desktop.
2. In VS Code, choose **Dev Containers: Reopen in Container**.
3. Wait for the post-create command to finish. It installs the Node dependencies,
   installs the bundled Python dependencies into `bundled/libs/`, creates the Bench and site, and enables Frappe developer mode.
4. Use **Run and Debug: Debug Extension and Python**. The Frappe web process can
   be started from the container terminal with:

   ```bash
   cd /home/frappe/bench-data/frappe-bench && bench start
   ```

The site is `frappe-vscode.localhost`; its initial administrator password is
`admin`. The forwarded web port is 8000.

`frappe-vscode.benchPath` points the extension at the container Bench. This is
needed because the extension source and Bench deliberately have separate roots.

## Running E2E tests inside the Dev Container

The Dev Container image (`.devcontainer/Dockerfile`) extends `docker.io/frappe/bench:latest` with `xvfb` and headless Electron libraries so the real VS Code Extension Host E2E suite runs directly against `/home/frappe/bench-data/frappe-bench` (using the same container stack as GitHub Actions CI):

```bash
bash .devcontainer/setup-e2e-app.sh   # Idempotently provisions & migrates the real `e2e_demo` app
python -m nox -s e2e                  # Runs all 10 feature-based E2E suites against the live bench
```

For full build, debugging, packaging, publishing, and dependency maintenance instructions, see [developer-docs/dev.md](../developer-docs/dev.md).

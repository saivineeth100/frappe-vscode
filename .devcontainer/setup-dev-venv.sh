#!/usr/bin/env bash
# Idempotently create the isolated extension dev/test virtualenv at
# `${workspaceFolder}/.venv` (backed by the `dev-venv` Docker volume in
# `.devcontainer/docker-compose.yml`) and install bootstrap tooling (`nox`,
# `pip-tools`) from `python/requirements-dev.txt`.
# Kept strictly separate from `/home/frappe/bench-data/frappe-bench/env`.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV_DIR="${FRAPPE_DEV_VENV:-$REPO_ROOT/.venv}"

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  echo "[devcontainer] Creating isolated dev/test virtualenv at $VENV_DIR..."
  python3 -m venv "$VENV_DIR"
fi

if ! "$VENV_DIR/bin/python" -c "import nox" >/dev/null 2>&1; then
  echo "[devcontainer] Installing python/requirements-dev.txt into $VENV_DIR..."
  "$VENV_DIR/bin/python" -m pip install \
    --disable-pip-version-check \
    --no-cache-dir \
    -r "$REPO_ROOT/python/requirements-dev.txt"
fi
echo "[devcontainer] Dev virtualenv ready: $VENV_DIR"

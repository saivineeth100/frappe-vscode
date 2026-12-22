#!/usr/bin/env bash
set -euo pipefail

# Configurable test repository settings (override via environment variables).
FRAPPE_TEST_BENCH_DIR="${FRAPPE_TEST_BENCH_DIR:-.frappe-bench}"
FRAPPE_REPO_URL="${FRAPPE_REPO_URL:-https://github.com/frappe/frappe.git}"
FRAPPE_REPO_BRANCH="${FRAPPE_REPO_BRANCH:-version-15}"
ERPNEXT_REPO_URL="${ERPNEXT_REPO_URL:-https://github.com/frappe/erpnext.git}"
ERPNEXT_REPO_BRANCH="${ERPNEXT_REPO_BRANCH:-version-15}"
FRAPPE_TEST_REPOS_DEPTH="${FRAPPE_TEST_REPOS_DEPTH:-1}"
SKIP_FRAPPE_TEST_REPOS="${SKIP_FRAPPE_TEST_REPOS:-0}"

# 1. Node.js dependencies
npm ci --no-audit --no-fund

# 2. Bundled Python runtime dependencies (packaged into ./bundled/libs)
python3 -m pip install --disable-pip-version-check --no-input \
  -t ./bundled/libs \
  --no-cache-dir \
  --implementation py \
  --no-deps \
  --upgrade \
  -r ./python/requirements.txt

# 3. Python runtime and test dependencies in the active environment
python3 -m pip install --disable-pip-version-check --no-input \
  -r ./python/requirements.txt \
  -r ./python/tests/requirements.txt

# 4. Clone or sync Frappe & ERPNext repositories for file-based testing
sync_repo() {
  local name="$1"
  local url="$2"
  local branch="$3"
  local target_dir="${FRAPPE_TEST_BENCH_DIR}/apps/${name}"

  if [[ -z "$url" ]]; then
    return 0
  fi

  local depth_args=()
  if [[ "${FRAPPE_TEST_REPOS_DEPTH}" != "0" ]]; then
    depth_args=(--depth "${FRAPPE_TEST_REPOS_DEPTH}")
  fi

  if [[ ! -d "${target_dir}/.git" ]]; then
    mkdir -p "${FRAPPE_TEST_BENCH_DIR}/apps"
    git clone --single-branch --branch "${branch}" "${depth_args[@]}" "${url}" "${target_dir}"
  else
    local current_url
    current_url="$(git -C "${target_dir}" remote get-url origin 2>/dev/null || true)"
    if [[ "${current_url}" != "${url}" ]]; then
      git -C "${target_dir}" remote set-url origin "${url}"
    fi
    git -C "${target_dir}" fetch "${depth_args[@]}" origin "${branch}"
    git -C "${target_dir}" checkout -B "${branch}" FETCH_HEAD
  fi
}

if [[ "${SKIP_FRAPPE_TEST_REPOS}" != "1" ]]; then
  sync_repo "frappe" "${FRAPPE_REPO_URL}" "${FRAPPE_REPO_BRANCH}"
  sync_repo "erpnext" "${ERPNEXT_REPO_URL}" "${ERPNEXT_REPO_BRANCH}"

  mkdir -p "${FRAPPE_TEST_BENCH_DIR}/sites"
  printf '%s\n%s\n' "frappe" "erpnext" > "${FRAPPE_TEST_BENCH_DIR}/sites/apps.txt"
fi

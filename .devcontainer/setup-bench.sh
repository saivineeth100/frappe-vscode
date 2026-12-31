#!/usr/bin/env bash
set -euo pipefail
unset VIRTUAL_ENV

bench_root="/home/frappe/bench-data/frappe-bench"
site_name="frappe-vscode.localhost"
frappe_branch="${FRAPPE_BRANCH:-version-16}"

if [[ ! -f "$bench_root/Procfile" ]]; then
  echo "[devcontainer] Initializing Frappe Bench ($frappe_branch) at $bench_root..."
  bench init --skip-redis-config-generation --frappe-branch "$frappe_branch" "$bench_root"
fi

cd "$bench_root"
bench set-config -g db_host mariadb
bench set-config -gp db_port 3306
bench set-config -g redis_cache redis://redis-cache:6379
bench set-config -g redis_queue redis://redis-queue:6379
bench set-config -g redis_socketio redis://redis-queue:6379
bench set-config -gp developer_mode 1

if [[ ! -d "sites/$site_name" ]]; then
  bench new-site "$site_name" \
    --db-root-username root \
    --db-root-password 123 \
    --mariadb-user-host-login-scope '%' \
    --admin-password admin
fi

bench use "$site_name"
echo "Frappe Bench is ready at $bench_root (site: $site_name)."

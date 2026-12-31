#!/usr/bin/env bash
# Wrapper for ms-vscode.extension-test-runner and nox E2E inside headless Linux Dev Containers.
# Uses `xvfb-run -a` when `xauth` is installed, or starts `Xvfb` directly on a free display
# (keeping stdout clean for JSON config discovery) if `xauth` is absent in an older container.
set -euo pipefail

if command -v xvfb-run >/dev/null 2>&1 && command -v xauth >/dev/null 2>&1; then
  exec xvfb-run -a "$@"
fi

if ! command -v Xvfb >/dev/null 2>&1; then
  exec "$@"
fi

display=99
while [[ -e "/tmp/.X${display}-lock" || -e "/tmp/.X11-unix/X${display}" ]]; do
  display=$((display + 1))
done

Xvfb ":${display}" -screen 0 1280x1024x24 -nolisten tcp >/dev/null 2>&1 &
xvfb_pid=$!
trap 'kill "$xvfb_pid" 2>/dev/null || true' EXIT

for _ in $(seq 1 50); do
  if [[ -S "/tmp/.X11-unix/X${display}" ]]; then
    break
  fi
  sleep 0.05
done

unset XAUTHORITY
DISPLAY=":${display}" "$@"

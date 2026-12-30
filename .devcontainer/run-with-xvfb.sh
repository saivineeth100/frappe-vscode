#!/usr/bin/env bash
# Wrapper for ms-vscode.extension-test-runner inside headless Linux Dev Containers.
# Always allocates a free virtual X display (-a) so concurrent/repeat runs never collide on :99.
set -euo pipefail
exec xvfb-run -a "$@"

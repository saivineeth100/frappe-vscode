# Developer environment and contribution workflow

## Start here

The [developer guide](dev.md) describes repository layout and local debugging. Use the [release procedure](release-procedure.md) for pinned native dependencies, verification and packaging. Run runtime verification in an isolated Docker environment with the intended interpreter and extension host. Do not use moving image tags or an existing development site's data as release evidence.

Use the single unified Nox setup command (inside `.devcontainer` or a local `.venv`) to install Node dependencies, populate `bundled/libs/` from `python/requirements.txt`, stage & smoke-test the pinned native Tree-sitter wheels in `bundled/native/`, and install Python test dependencies from `python/tests/requirements.txt`:

```bash
python -m pip install -r python/requirements-dev.txt
python -m nox -s setup
```

## Exact checkout and Git controls

Before implementation, identify the assigned checkout, current branch/HEAD, workspace trust and scope. Inspect dirty, staged and untracked files before editing. These read-only commands establish the baseline:

```bash
git rev-parse HEAD
git rev-parse HEAD^{tree}
git status --porcelain=v1 -uall
git diff --name-status
git diff --cached --name-status
```

If Git metadata is unavailable, use an exact tree manifest. Protect unrelated work; never reset, stash, clean, force checkout or overwrite it. Work in dependency order within authorized scope.

Use substantive comments for algorithms, transformations, concurrency and safety safeguards, plus positive, negative, edge and regression tests. Review the complete diff, including added files; run `git diff --check` and inspect staged and unstaged changes. Commit coherent verified changes within the implementation authorization. Destructive actions, scope expansion, dependency changes and publication require separate authorization.

Do not repeat historical audits or require approval for every routine implementation task.

```mermaid
flowchart TD
    A[Owner checkout and exact baseline] --> B[Read-only preflight and reuse proof]
    B --> C{Changes within authorized scope?}
    C -->|No| D[Stop for scoped authorization]
    C -->|Yes| E[Implement a coherent task]
    E --> F[Targeted actual Docker verification]
    F --> G{Evidence and Git scope valid?}
    G -->|No| D
    G -->|Yes| H[Review exact diff and commit within authority]
    H --> I[Record commit and test results]
```

## Locked verification commands

The following commands are the focused evidence portion of host docker and release gates. They are illustrative for an already provisioned, authorized disposable service with exact pins and candidate.

Do not enter the existing owner's service unless it is the explicitly designated isolated verification environment. reproducible build and deployment is controlling for package staging.

Use external evidence storage, not the checkout. If dependency locks already match, reuse the verified environment; no redundant provisioning. If runner or path is missing, mark BLOCKED and request authorization; do not invent alternatives.

```bash
# Host launcher only, after owner confirms the exact isolated Compose service
docker compose -f .devcontainer/docker-compose.yml exec -u frappe frappe bash
# All subsequent commands inside Docker (uses isolated /workspace/frappe-vscode/.venv)
set -euo pipefail
cd /workspace/frappe-vscode
export PYTHONDONTWRITEBYTECODE=1
EVIDENCE="$(mktemp -d /tmp/frappe-diagnostics-evidence.XXXXXX)"
python --version | tee "$EVIDENCE/python-version.txt"
node --version | tee "$EVIDENCE/node-version.txt"
git rev-parse HEAD | tee "$EVIDENCE/source-commit.txt"
git status --porcelain=v1 | tee "$EVIDENCE/source-status.txt"
sha256sum python/requirements.txt python/requirements-dev.txt python/tests/requirements.txt package-lock.json > "$EVIDENCE/locks.sha256"
python -m pip freeze > "$EVIDENCE/pip-freeze.txt"
npm ls --all --json > "$EVIDENCE/npm-tree.json"
python -m pytest python/tests --collect-only -q > "$EVIDENCE/pytest-collection.txt"
# Example only for the owning diagnostic registry/runner gate (conftest.py auto-loads python/ and bundled/libs/):
python -m pytest python/tests/diagnostics/test_registry.py python/tests/diagnostics/test_service.py --junitxml="$EVIDENCE/targeted.xml"
```

Run the exact collected node(s) relevant to the authorized slice. For final integrated evidence (not on every small change), host docker and release gates run `python -m nox -s lint`, `python -m nox -s tests -- --junitxml="$EVIDENCE/pytest-full.xml"`, and `python -m nox -s e2e -- --packaged` (or `python -m nox -s e2e_docker -- --packaged` from the host).

Lock changes are separate reviewed work. performance and packaging contracts target packaging uses its deterministic stages rather than the generic universal package invocation. 

For actual host testing, use the host docker and release gates compiled test driver and reproducible build and deployment installed exact VSIX on an isolated profile; verify the actual installed extension path and Python native origin, do not substitute development path for installed release evidence. See [verification and release](verification-and-release.md) and [publication](release-procedure.md). Runtime Frappe test probes use disposable pinned sites and certificates; never run live commands against customer sites.

Use [security](security.md) for authorization boundaries and [architecture](architecture.md) for service ownership.

## Qualification prerequisites

Pin exact framework/app/Bench commits and membership/order, image digests, interpreter and SOABI, Node/npm/pip, DB/Redis, SQLite, client/host, Python extension and fixtures before claiming support. Floating branch/image tags or version-family names are not certificates. Use the qualified isolated Docker service for executable verification. Actual released-cache history is required before migration; exact native wheel and installed-host evidence before promotion. See [release procedure](release-procedure.md) and [verification](verification-and-release.md).

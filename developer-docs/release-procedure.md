# Packaging, support and release procedure

**In this guide**

- [Release scope](#release-scope)
- [Dependencies and supported platforms](#dependencies-and-supported-platforms)
- [Immutable staging and artifact identity](#immutable-staging-and-artifact-identity)
- [Exact package content contract](#exact-package-content-contract)
- [Publish the verified artifact](#publish-the-verified-artifact)
- [Release evidence](#release-evidence)


## Release scope

CI performs verification and never publishes. Release requires explicit authorization for the exact tested, immutable VSIX, package version, tag and publication channel. A passing build or downloaded wheel alone is not sufficient. The diagnostics release can be qualified independently of unrelated features. Follow the [verification guide](verification-and-release.md) and use the same artifact that passed the release gates; do not rebuild it during promotion.

## Dependencies and supported platforms

Preserve existing runtime lock: attrs 26.1.0, cattrs 26.2.1, lsprotocol 2025.0.0, packaging 26.4, parso 0.8.8, pygls 3.0.0, typing-extensions 4.16.0. native pins: `tree-sitter==0.27.0`, `tree-sitter-javascript==0.25.0`. They are not latest-version recommendations; selected as a concrete feasibility pair with wheel metadata for regular CPython 3.11–3.14 on mainstream platforms. Verify native imports and grammar ABI compatibility on each supported target. Both release pages list Python >=3.10/3.11, MIT license; wheel publication does not prove import or security suitability.

Source: [binding release files](https://pypi.org/project/tree-sitter/0.27.0/#files), [grammar release files](https://pypi.org/project/tree-sitter-javascript/0.25.0/#files). Verify artifacts against publisher SHA-256, license, wheel RECORD and vulnerability policy before acceptance. Keep Semgrep outside runtime. SQLite is stdlib sqlite3; record runtime SQLite version, WAL/locking capabilities, do not add alternate SQL library.

Existing Node direct locks (not installed proof):

| Package | Exact version in supplied lock |
|---|---|
| `@vscode/python-extension` | 1.0.6 |
| `dotenv` | 18.0.10 |
| `fs-extra` | 11.4.1 |
| `vscode-languageclient` | 12.0.0 |
| `@types/fs-extra` | 11.0.4 |
| `@types/node` | 22.20.8 |
| `@types/vscode` | 1.150.0 |
| `@vscode/vsce` | 4.1.1 |
| `eslint` | 10.17.0 |
| `prettier` | 3.10.3 |
| `ts-loader` | 9.6.2 |
| `typescript` | 6.0.3 |
| `typescript-eslint` | 8.79.0 |
| `webpack` | 5.114.5 |
| `webpack-cli` | 8.0.0 |

Preserve transitive package-lock.json integrity entries. Node exact patch and npm version not supplied; `.nvmrc` only 22. @types/vscode lock 1.150.0 exceeds declared min ^1.109.0; compile against approved exact minimum-compatible declarations or explicit version API checks, verify actual min host.

Use pinning types to 1.109.0 conditional on artifact availability and compiling all existing features; no silent min-version raise. Nox 2026.12.24, pip-tools 7.7.0 are actual dev lock pins (`python/requirements-dev.txt`); pure-Python test lock `pytest==9.2.0` (`python/tests/requirements.txt`) is installed into the dev venv by `python -m nox -s setup` and kept strictly separate from `bundled/libs/`. Lock update is a distinct reviewed operation; freeze exact pip/wheel build tooling as part of environment pin manifest.

Each cell describes public metadata only. Binding tags cp311-cp311, cp312-cp312, cp313-cp313, cp314-cp314 are required per target; grammar tag cp310-abi3. Use regular GIL-enabled CPython, 64-bit. Exact effective host OS/CPU/ABI may be stricter than wheel tags; VS Code runtime OS requirements also apply. Use marketplace target nomenclature from [VS Code platform packaging](https://code.visualstudio.com/api/working-with-extensions/publishing-extension#platform-specific-extensions).

| Target | Binding wheel platform family | Grammar platform family | Release disposition |
|---|---|---|---|
| linux-x64 | manylinux x86_64 glibc >=2.17 | manylinux x86_64 | Primary Docker host candidate; four minors required |
| linux-arm64 | manylinux aarch64 glibc >=2.17 | manylinux aarch64 | Candidate, requires actual ARM64 Docker worker and host |
| win32-x64 | win_amd64 | win_amd64 | Candidate, native Windows evidence blocked by current Linux-only Docker verification setup |
| win32-arm64 | win_arm64 | win_arm64 | Candidate, actual Windows ARM64 host required |
| darwin-x64 | macosx x86_64 (3.14 binding minimum 10.15) | macosx x86_64 | Candidate, actual macOS host evidence not available under current Docker scope |
| darwin-arm64 | macosx_11_0_arm64 | macosx_11_0_arm64 | Candidate, actual macOS host evidence not available under current Docker scope |
| alpine-x64 | musllinux_1_2_x86_64 | musllinux_1_2_x86_64 | Metadata candidate only, proposed excluded from first release pending host/bench verification |
| alpine-arm64 | No matching binding wheel in listed 0.27.0 release | musllinux_1_2_aarch64 | Unsupported by selected pair; no sdist fallback |
| linux-armhf / web / 32-bit | No supported selected matrix | Not sufficient | Unsupported, explicit product scope decision |
| PyPy, free-threaded CPython, CPython outside 3.11–3.14 | Not selected | Not sufficient | Unsupported native runtime, no ABI guessing |

For six mainstream targets, 24 binding cells and six grammar wheel selections, all must be manifest-verified before relevant artifact build; 24 runtime import cells; host acceptance at minimum 1.109.0 and an exact approved additional supported host version per claimed topology.

No claim that v14 Frappe necessarily uses supported CPython; certificates only on actual supported interpreter/framework combinations. Do not silently drop earlier functionality or platforms: owner approves exclusion or additional verification path before release. Under Docker-only restriction, native Windows/macOS cells remain blocked, not declared tested by cross-extraction. Remote SSH/WSL/Dev Containers select server extension-host OS/arch, not client UI OS. Need actual remote-host tests, not just local Linux test.

Windows client connected to Linux Docker uses Linux payload, conditional. Unsupported or mismatched server interpreter reports actionable capability status, no misleading complete diagnostics.

release qualification Host session manager expands the six mainstream targets into 24 ABI cells and six grammar selections. Qualify each combination before declaring support. Native Windows/macOS cannot be certified by Linux cross-extraction; ARM and actual remote topology require actual applicable hosts. Current exact cell matrix (runtime/framework combinations and host requirements remain the common original Host session manager fields):

| target | python_abi | binding | binding_platform | grammar | grammar_platform | status |
| --- | --- | --- | --- | --- | --- | --- |
| linux-x64 | cp311-cp311 | tree-sitter==0.27.0 | manylinux x86_64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux x86_64 | Primary Docker candidate; actual pinned host/import not run |
| linux-x64 | cp312-cp312 | tree-sitter==0.27.0 | manylinux x86_64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux x86_64 | Primary Docker candidate; actual pinned host/import not run |
| linux-x64 | cp313-cp313 | tree-sitter==0.27.0 | manylinux x86_64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux x86_64 | Primary Docker candidate; actual pinned host/import not run |
| linux-x64 | cp314-cp314 | tree-sitter==0.27.0 | manylinux x86_64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux x86_64 | Primary Docker candidate; actual pinned host/import not run |
| linux-arm64 | cp311-cp311 | tree-sitter==0.27.0 | manylinux aarch64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux aarch64 | Requires actual ARM64 Docker worker and host;  |
| linux-arm64 | cp312-cp312 | tree-sitter==0.27.0 | manylinux aarch64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux aarch64 | Requires actual ARM64 Docker worker and host;  |
| linux-arm64 | cp313-cp313 | tree-sitter==0.27.0 | manylinux aarch64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux aarch64 | Requires actual ARM64 Docker worker and host;  |
| linux-arm64 | cp314-cp314 | tree-sitter==0.27.0 | manylinux aarch64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux aarch64 | Requires actual ARM64 Docker worker and host;  |
| win32-x64 | cp311-cp311 | tree-sitter==0.27.0 | win_amd64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_amd64 | BLOCKED native Windows topology under current Docker-only qualification |
| win32-x64 | cp312-cp312 | tree-sitter==0.27.0 | win_amd64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_amd64 | BLOCKED native Windows topology under current Docker-only qualification |
| win32-x64 | cp313-cp313 | tree-sitter==0.27.0 | win_amd64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_amd64 | BLOCKED native Windows topology under current Docker-only qualification |
| win32-x64 | cp314-cp314 | tree-sitter==0.27.0 | win_amd64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_amd64 | BLOCKED native Windows topology under current Docker-only qualification |
| win32-arm64 | cp311-cp311 | tree-sitter==0.27.0 | win_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_arm64 | BLOCKED actual native Windows ARM64 host |
| win32-arm64 | cp312-cp312 | tree-sitter==0.27.0 | win_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_arm64 | BLOCKED actual native Windows ARM64 host |
| win32-arm64 | cp313-cp313 | tree-sitter==0.27.0 | win_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_arm64 | BLOCKED actual native Windows ARM64 host |
| win32-arm64 | cp314-cp314 | tree-sitter==0.27.0 | win_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_arm64 | BLOCKED actual native Windows ARM64 host |
| darwin-x64 | cp311-cp311 | tree-sitter==0.27.0 | macosx x86_64 (3.14 minimum 10.15) | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx x86_64 | BLOCKED native macOS topology |
| darwin-x64 | cp312-cp312 | tree-sitter==0.27.0 | macosx x86_64 (3.14 minimum 10.15) | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx x86_64 | BLOCKED native macOS topology |
| darwin-x64 | cp313-cp313 | tree-sitter==0.27.0 | macosx x86_64 (3.14 minimum 10.15) | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx x86_64 | BLOCKED native macOS topology |
| darwin-x64 | cp314-cp314 | tree-sitter==0.27.0 | macosx x86_64 (3.14 minimum 10.15) | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx x86_64 | BLOCKED native macOS topology |
| darwin-arm64 | cp311-cp311 | tree-sitter==0.27.0 | macosx_11_0_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx_11_0_arm64 | BLOCKED native macOS topology |
| darwin-arm64 | cp312-cp312 | tree-sitter==0.27.0 | macosx_11_0_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx_11_0_arm64 | BLOCKED native macOS topology |
| darwin-arm64 | cp313-cp313 | tree-sitter==0.27.0 | macosx_11_0_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx_11_0_arm64 | BLOCKED native macOS topology |
| darwin-arm64 | cp314-cp314 | tree-sitter==0.27.0 | macosx_11_0_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx_11_0_arm64 | BLOCKED native macOS topology |

## Immutable staging and artifact identity

```
bundled/libs/                     # pure runtime packages + metadata/licenses
bundled/native/manifest.json      # target, exact versions, file digests, ABI choices
bundled/native/<target>/cp311/tree_sitter/ ...
bundled/native/<target>/cp312/tree_sitter/ ...
bundled/native/<target>/cp313/tree_sitter/ ...
bundled/native/<target>/cp314/tree_sitter/ ...
bundled/native/<target>/grammar/tree_sitter_javascript/ ...
```

Each cp directory also includes its dist-info; grammar includes its own. Only one target per VSIX; no duplicate binding packages on sys.path. Build manifest schema: target string from table, python_cells list of four records `{python_tag,abi_tag,wheel_filename,wheel_sha256,relative_root,files:[{path,sha256,bytes}]}`, grammar record same without per-minor duplication, pure records and manifest schema version.

Reject duplicate entries, absolute/parent paths, symlinks, unlisted native binary or unexpected root. Bootstrap `python/lsp_common/native_bundle.py::configure_native_bundle()` uses actual sys.implementation, version_info, sysconfig SOABI, pointer width, platform.machine/system, libc tags and immutable installed target manifest. Cross-check Python process target with extension-host target when provided; standalone selects installed target manifest directly. Verify selected roots under immutable extension installation, hash selected payload, validate loaded module origins and exact versions, grammar Language ABI within binding advertised compatibility range.

Use one binding and grammar, instantiate request/worker-local Parser and share immutable language only after probe. Never select a different minor after import failure. Do not insert workspace/bench-controlled paths ahead of native packages. LSP and stdio bootstrap call same helper before imports; embedded MCP shares already configured engine. `fromEnvironment` remains an explicit existing import strategy for unrelated pure packages; native pair always from exact bundled payload, no environmental parser override or fallback.

Pin/certify pure package compatibility in either supported import strategy; no silent fallback for failed diagnostics. diagnostic evidence contracts must reconcile existing explicit path/custom server override contract: arbitrary external server not certified by this VSIX; retain ordinary feature behavior but no claim of verified native diagnostics for mismatched server. Report typed startup/analysis capability failure (not new diagnostic ID).

No executable fixes or complete JS/embedded coverage when native parser unavailable, preserve independently proven other-domain behavior if initialization permits; release candidate fails required native gate.

reproducible build and deployment pins the source tree, lock digests, image digests, exact per-minor executable/SOABI/digest, Node/npm/pip and artifact digests, framework/app commits, DB/Redis, SQLite, host executable, Python extension VSIX and remote server. Missing or changed required pin blocks the cell. `build/native-wheel-lock.json` records exact filename, source URL, SHA-256, package/version, PEP425 tag, target/ABI and license; require hashes for pure runtime locks too. Fetch only approved binary wheels with per-cell selection and no dependency resolution alternatives.

Verify SHA-256, RECORD, wheel contents, license and vulnerabilities; no sdist fallback or runtime install. Run the following staging procedure only when its build helpers exist in the assigned checkout and the environment is qualified.

```bash
# Docker service already provisioned from approved immutable pins, with isolated mounts
set -euo pipefail
: "${VERIFY_IMAGE:?approved image@sha256 digest required}"
: "${STAGE:?fresh isolated candidate staging checkout required}"
: "${EVIDENCE:?external evidence directory required}"
: "${WHEELHOUSE:?approved offline wheel artifacts required}"
: "${TARGET:?approved VSIX target required}"
# Run in the pinned Docker verification service; verify exact mounts before use.
cd "$STAGE"
python build/package_native.py --pins build/verification-pins.json --lock build/native-wheel-lock.json --wheelhouse "$WHEELHOUSE" --target "$TARGET" --stage-root "$STAGE"
npm ci --offline
npm run typecheck
npm run lint
npm test

# vsce invokes existing vscode:prepublish -> npm run package exactly once
./node_modules/.bin/vsce package --target "$TARGET" --no-dependencies -o "$EVIDENCE/frappe-vscode-$TARGET.vsix"
python build/verify-package.py --pins build/verification-pins.json --target "$TARGET" --vsix "$EVIDENCE/frappe-vscode-$TARGET.vsix" --evidence "$EVIDENCE"
sha256sum "$EVIDENCE/frappe-vscode-$TARGET.vsix" > "$EVIDENCE/vsix.sha256"
```

Use two clean isolated stages, exact locked toolchain, no floating network resolution. Canonical archive entry hashes must match; record raw VSIX hashes separately (ZIP metadata can differ). Native import and language/grammar ABI probe for every relevant regular CPython minor with actual installed payload, compare parser semantics and source-map fixtures.

Use actual minimum VS Code 1.109.0 and additional exact supported host version, pinned Python extension and actual topology. No unsupported fallback. Evidence bundle remains external; use [verification](verification-and-release.md).

## Exact package content contract

Require package.json manifest, LICENSE/README/SUPPORT/CHANGELOG, dist/extension.js and approved sourcemap, resources and five skills + instruction, production Python packages/scripts incl LSP and MCP, shared bundled pure libs, selected native roots (four minors + one grammar) and metadata/licenses/manifest. Inspect ZIP exact paths/entry digests, VSIX target metadata, manifest command/config references and executable contents. Current .vscodeignore excludes `bundled/libs/*.dist-info/**`; amend to retain needed distribution metadata/license and version checks.

Exclude raw wheelhouse, other target binaries, tests, benchmarks, runtime probe sources, Semgrep executable/YAML/fixtures, test dependencies, caches/SQLite/WAL, credentials, local workspace data, source planning docs, requirements/ and implementation-plan/, build scripts/pins with local paths, `.git`, devcontainer, node_modules, TS sources, pyc and dev tools; package-lock is build provenance external, not required runtime. Source map reviewed for secrets, existing debug behavior retained. Record compressed VSIX and extracted byte sizes.

No copying Frappe/ERPNext source into package. Required third-party notices retained; package immutable after verification. `vsce ls` alone insufficient: inspect final actual archive and installed file paths.

## Publish the verified artifact

CI builds and verifies immutable target-specific VSIX artifacts but never publishes. Keep credentials out of test jobs. Publication requires explicit owner authorization for the exact verified artifact hashes and qualified support scope. Validate tags of the form `tag-` followed by optional `v`, `X.Y.Z` and optional `-prerelease` or `-beta`; the manifest version must agree and the release channel must match.

Publish the same verified files and attach them and their manifest to GitHub Release. Do not build again in the publishing job or fall back to a universal VSIX. A failed or unsupported required cell blocks publication; any exclusion requires explicit scope approval.

Cache cutover follows the [SQLite migration decision](source-index.md#wal-pressure-and-migration): verify extension-owned identity and released-schema history before any rebuild. Unknown or incompatible released schema requires resolution, never automatic deletion. Rollback explicitly reinstalls a separately verified previous release; it cannot mix native or legacy parsers or cache layouts. Startup failure never triggers implicit installs, Bench operations, settings writes or source changes. Unqualified methods and platforms cannot be advertised.

```mermaid
flowchart LR
    A[Immutable pins and exact source] --> B[Two clean target stages]
    B --> C[Compare canonical entry hashes]
    C --> D[Installed artifact and native ABI proof]
    D --> E{All applicable gates pass?}
    E -->|No| F[Retain FAIL or BLOCKED evidence]
    E -->|Yes| G[Owner approves exact hash and scope]
    G --> H[Validate tag version and channel]
    H --> I[Publish same verified artifact]
    I --> J[Attach exact artifacts and manifest]
```

## Release evidence

External evidence bundle: `pins.json`, `source-manifest.json`, `wheel-manifest.json`, `package-manifest.json`, `vsix.sha256`, `test_results.json`, `runtime-certificates.json`, `host-capabilities.json`, `benchmark-results.json`, `benchmark-samples.jsonl`, `operation-counts.json`, `commands.jsonl`, sanitized stdout/stderr and return codes. Every result includes exact source/lock/artifact/environment hash and target, status PASS/FAIL/BLOCKED/NOT_RUN, timestamps, command, elapsed and raw evidence ref. Never treat a missing report or skipped test as passed. Retain raw data to allow independent recalculation. No telemetry uploads by engine.

Verification evidence remains outside the VSIX; bundle only the package allowlist. Rollback uses separately approved previous release; do not mix legacy parser, native ABI or incompatible persistence in the same candidate. No release or support qualification has been performed.

# Publishing to the VS Code Marketplace

The Marketplace identifier is `saivineeth.frappe-vscode`. For dependency pins, platform targets, VSIX verification, artifact hashes, and owner qualification gates, see the [packaging and release procedure](release-procedure.md) and [verification and release](verification-and-release.md).

## Workflows & Release Channels

| Workflow | Trigger | Publishes to Marketplace? | Purpose |
|---|---|---|---|
| [ci.yml](../.github/workflows/ci.yml) | Push / PR to `main`, `master` | **No** | Runs ESLint, TypeScript check, TS/Python tests, bundles `bundled/libs/`, packages `frappe-vscode.vsix`, and uploads it as a build artifact. |
| [release.yml](../.github/workflows/release.yml) | Explicit push of tags matching `tag-*` | **Yes (owner-authorized tag)** | Verifies tag format (`^tag-v?([0-9]+\.[0-9]+\.[0-9]+)(-(prerelease|beta))?$`) matches numeric `package.json` `version`, runs lint/typecheck/tests, builds VSIX, publishes to Marketplace (with `--pre-release` for `-beta`/`-prerelease`), and creates a GitHub Release. |

Regular CI (`ci.yml`) never publishes. Only an explicit owner-approved `tag-*` release tag matching `package.json` and passing all [release gates](verification-and-release.md) triggers publication.

## Authentication (Trusted Publishing / OIDC)

[release.yml](../.github/workflows/release.yml) publishes via **Visual Studio Marketplace Trusted Publishing** using GitHub Actions OIDC (`npx vsce publish --oidc` with `@vscode/vsce` `4.1.1+`) — no long-lived `VSCE_PAT` secret is stored or used:

- Top-level workflow permissions are restricted to `contents: read`; only the `publish-marketplace` job requests `contents: write` (for creating the GitHub Release) and `id-token: write` (for minting the OIDC token with audience `marketplace.visualstudio.com`).
- Configure a matching Trusted Publishing policy under publisher `saivineeth` in the Visual Studio Marketplace matching the GitHub owner, repository, workflow filename (`release.yml`), and optional GitHub Environment (if pinned, set `environment: <name>` on the `publish-marketplace` job).
- Delete any legacy `VSCE_PAT` repository secret once verified. Do not pass `--oidc` in local `npm run vsce-publish` scripts, because `@vscode/vsce` OIDC authentication is GitHub Actions–only.

Update [CHANGELOG.md](../CHANGELOG.md) only for verified changes. Direct users to [SUPPORT.md](../SUPPORT.md) for supported versions and installation help.

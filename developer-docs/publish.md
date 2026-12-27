# Publishing to the VS Code Marketplace

The Marketplace identifier is `saivineeth.frappe-vscode`. For dependency pins, platform targets, VSIX verification, artifact hashes, and owner qualification gates, see the [packaging and release procedure](release-procedure.md) and [verification and release](verification-and-release.md).

## Workflows & Release Channels

| Workflow | Trigger | Publishes to Marketplace? | Purpose |
|---|---|---|---|
| [ci.yml](../.github/workflows/ci.yml) | Push / PR to `main`, `master` | **No** | Runs ESLint, TypeScript check, TS/Python tests, bundles `bundled/libs/`, packages `frappe-vscode.vsix`, and uploads it as a build artifact. |
| [release.yml](../.github/workflows/release.yml) | Explicit push of tags matching `tag-*` | **Yes (owner-authorized tag)** | Verifies tag format (`^tag-v?([0-9]+\.[0-9]+\.[0-9]+)(-(prerelease|beta))?$`) matches numeric `package.json` `version`, runs lint/typecheck/tests, builds VSIX, publishes to Marketplace (with `--pre-release` for `-beta`/`-prerelease`), and creates a GitHub Release. |

Regular CI (`ci.yml`) never publishes. Only an explicit owner-approved `tag-*` release tag matching `package.json` and passing all [release gates](verification-and-release.md) triggers publication. Keep Marketplace credentials (`VSCE_PAT` or Entra ID `--azure-credential`) confined to the authorized publication job.

Update [CHANGELOG.md](../CHANGELOG.md) only for verified changes. Direct users to [SUPPORT.md](../SUPPORT.md) for supported versions and installation help.

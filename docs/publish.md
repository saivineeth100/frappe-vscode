# Publishing to the VS Code Marketplace

Releases for **`saivineeth.frappe-vscode`** are automated through GitHub Actions and **never** publish on regular commits or pull requests. Publishing happens **only** when a matching release tag is pushed.

---

## 1. Workflow Overview

| Workflow | Trigger | Publishes to Marketplace? | Purpose |
| --- | --- | --- | --- |
| [ci.yml](../.github/workflows/ci.yml) | Push / PR to `main`, `master` | **No** | Runs ESLint, TypeScript check, TS/Python tests, bundles `bundled/libs/`, packages `frappe-vscode.vsix`, and uploads it as a private GitHub Actions build artifact (`frappe-vscode-vsix`). |
| [release.yml](../.github/workflows/release.yml) | Push tags matching `tag-*` | **Yes** | Validates tag format & `package.json` version, runs the full TS + Python test suite, packages `frappe-vscode.vsix`, publishes to the VS Code Marketplace, and creates a GitHub Release. |

---

## 2. Tag Format & Release Channels

`release.yml` validates every `tag-*` push against:

```regex
^tag-v?([0-9]+\.[0-9]+\.[0-9]+)(-(prerelease|beta))?$
```

| Tag Example | Channel | Marketplace Flag | GitHub Release Flag |
| --- | --- | --- | --- |
| `tag-0.0.3`, `tag-v0.0.3` | Stable release | `vsce publish --packagePath frappe-vscode.vsix` | Standard release |
| `tag-0.0.3-beta`, `tag-v0.0.3-beta` | Pre-release | `vsce publish --packagePath frappe-vscode.vsix --pre-release` | `--prerelease` |
| `tag-0.0.3-prerelease`, `tag-v0.0.3-prerelease` | Pre-release | `vsce publish --packagePath frappe-vscode.vsix --pre-release` | `--prerelease` |
| `tag-foo`, `tag-0.0.3-alpha`, `tag-0.0.3-rc1` | Rejected | Workflow fails immediately before checkout/publish | None |
| `v0.0.3`, `0.0.3` | Ignored | Does not trigger `release.yml` | None |

> [!IMPORTANT]
> **Why `package.json` stays numeric `X.Y.Z`:**
> The VS Code Marketplace does not allow `-beta` or `-prerelease` suffixes inside `package.json`'s `"version"` field. Always keep `"version"` as numeric `X.Y.Z` (for example, `"0.0.3"`), even for `-beta` or `-prerelease` tags; the workflow detects `-beta` / `-prerelease` from the git tag and passes `--pre-release` to `vsce publish`.

---

## 3. One-Time Repository Setup

Before pushing your first release tag, configure the Marketplace token secret in GitHub:

1. Sign in to Azure DevOps (`https://dev.azure.com/{organization}`) associated with publisher `saivineeth`.
2. Go to **User settings -> Personal access tokens -> New Token**.
3. Under **Organization**, select your specific organization (avoid *All accessible organizations*; Microsoft is retiring Azure DevOps Global PATs).
4. Under **Scopes**, select **Custom defined -> Show all scopes -> Marketplace -> Manage**.
5. In your GitHub repository, open **Settings -> Secrets and variables -> Actions -> New repository secret**:
   - **Name:** `VSCE_PAT`
   - **Value:** the PAT created above.

---

## 4. Releasing a New Version

1. Make sure `main` is green in [CI](../.github/workflows/ci.yml).
2. Update `"version"` in [package.json](../package.json) to match the numeric `X.Y.Z` version you plan to tag (and update [CHANGELOG.md](../CHANGELOG.md)).
3. Commit and push to `main`:

   ```bash
   git add package.json CHANGELOG.md
   git commit -m "chore: bump version to 0.0.3"
   git push origin main
   ```

4. Create and push the release tag:

   - **Pre-release (beta / prerelease):**

     ```bash
     git tag tag-0.0.3-beta
     git push origin tag-0.0.3-beta
     ```

     *(or `tag-0.0.3-prerelease` / `tag-v0.0.3-beta`)*

   - **Stable release:**

     ```bash
     git tag tag-0.0.3
     git push origin tag-0.0.3
     ```

     *(or `tag-v0.0.3`)*

5. Monitor the **Release & Publish** workflow in GitHub Actions. Once complete, verify:
   - Extension page on Visual Studio Marketplace (`saivineeth.frappe-vscode`) shows the new version (with the **Pre-Release** badge if tagged `-beta` or `-prerelease`).
   - GitHub Releases lists the release with `frappe-vscode.vsix` attached and generated release notes (configured via [.github/release.yml](../.github/release.yml)).

---

## 5. Manual Local Publish (Fallback)

If you need to publish from a local machine instead of CI:

```bash
npm ci
npm run lint
npm run typecheck
npm test
npm run package
python -m pip install --disable-pip-version-check -t ./bundled/libs --no-cache-dir --implementation py --no-deps --upgrade -r ./python/requirements.txt
python -m unittest discover -s python/tests -p "test_*.py" -v
npm run vsce-package

# Stable:
npx vsce publish --packagePath frappe-vscode.vsix

# Pre-release:
npx vsce publish --packagePath frappe-vscode.vsix --pre-release
```

---

## 6. Troubleshooting

| Error | Cause | Fix |
| --- | --- | --- |
| `Tag '...' does not match tag-{v} or tag-{v}-{prerelease|beta}` | Tag missing `tag-` prefix or using unsupported suffix (`-alpha`, `-rc1`) | Delete the bad tag and push a tag matching `tag-X.Y.Z`, `tag-vX.Y.Z`, `tag-X.Y.Z-beta`, or `tag-X.Y.Z-prerelease`. |
| `package.json version (...) does not match release tag version (...)` | `"version"` in `package.json` differs from the tag | Update `package.json` `"version"`, commit to `main`, and re-tag at that commit. |
| `VSCE_PAT secret is not configured` | Missing repository secret in GitHub Actions | Add `VSCE_PAT` in **Settings -> Secrets and variables -> Actions**. |
| `gh release create` fails because release already exists | Re-running a tag that already created a GitHub Release | Delete the draft/existing GitHub Release for that tag or increment patch version before tagging. |

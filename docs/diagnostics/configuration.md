# Choose which diagnostics to show

[Home](../index.md) · [All diagnostics](README.md) · [Quick fixes](quick-actions.md)

By default, 74 checks are on and 12 optional checks are off. Teams can use different coding conventions without turning every stylistic preference into an error. Use the canonical rule code from the Problems panel.

## Change a rule

In your VS Code workspace `settings.json`, for example, enable the optional single-parameter naming check and lower its severity to information:

```json
{
  "frappe-vscode.diagnostics.rules": {
    "FR-QL-001": { "enabled": true, "severity": "info" }
  }
}
```

Available severity values are `error`, `warning` and `info`. To turn an ordinary rule off, use `"enabled": false`. There is no separate named-profile setting: a team or security-review preference is a set of ordinary rule overrides. `FR-SYS-001` cannot be suppressed or downgraded while diagnostics are enabled.

## Focus on your app

For example, turn off diagnostics in the framework app while keeping metadata available for your own app:

```json
{
  "frappe-vscode.diagnostics.apps": {
    "frappe": { "enabled": false }
  }
}
```

Use `frappe-vscode.diagnostics.sites` for site-specific policies (with an optional `apps` map inside each site), and `frappe-vscode.diagnostics.suppressions` for workspace-level scoped suppressions:

```json
{
  "frappe-vscode.diagnostics.suppressions": [
    {
      "paths": ["apps/my_app/my_app/legacy/**/*.js"],
      "rules": ["FR-CR-008"],
      "reason": "Legacy form scripts scheduled for migration"
    }
  ]
}
```

Settings apply to the app owning the file, not the app defining a referenced DocType. Setting `frappe-vscode.diagnostics.enabled: false` disables all Frappe extension diagnostics globally (VS Code's built-in Python/JS servers continue reporting language syntax errors). To mute non-diagnostic editor features per app, see [Per-workspace and per-site LSP app toggles](../bench-and-sites.md#per-workspace-and-per-site-lsp-app-toggles).

## Share settings with your team

At the root of an app checkout (for example `apps/my_app/frappe-diagnostics.json`), create the team policy file. Use valid JSON, not comments or trailing commas. Example:

```json
{
  "rules": {
    "FR-SEC-001": { "severity": "error" }
  },
  "suppressions": [
    {
      "paths": ["my_app/legacy/**/*.js"],
      "rules": ["FR-CR-008"],
      "reason": "Legacy compatibility migration"
    }
  ]
}
```

Suppression paths are relative to the app checkout root. Use exact rule IDs and a meaningful reason. Save the policy file before expecting it to take effect.

## Which settings win?

The following diagram shows how more specific settings override less specific ones for an ordinary rule. Suppressions are cumulative, and the global master switch still applies.

```mermaid
flowchart TD
    A[Default rule settings] --> B[Workspace rule settings]
    B --> C[App team policy]
    C --> D[Workspace app settings]
    D --> E[Active site settings]
    E --> F[Active site and app settings]
```

For ordinary rules, the most specific explicit enablement and severity settings apply, subject to the master and scope switches. Within an app or site policy, a `severityMap` can remap an incoming severity before an explicit rule override. A higher policy cannot undo an inherited suppression.

## Suppress an intentional occurrence

Use a comment when you understand why a particular finding should be ignored, and keep the suppression local when possible:

```javascript
// frappe-ignore: FR-CR-008
cur_frm.refresh();
```

In Python, use `# frappe-ignore: FR-CR-008` at an applicable finding location instead of `//`. Use the actual rule ID, not a category wildcard. Strict JSON does not allow comments: use scoped policy instead.

Existing `nosemgrep` comments can suppress matching upstream rule support. They do not necessarily hide an independent native diagnostic for the same code. To hide a whole ordinary canonical finding, use `frappe-ignore` with its FR code, where allowed.

If a setting is invalid, correct it rather than assuming validation has succeeded. [Find the default for a rule](README.md#find-a-rule-by-code).

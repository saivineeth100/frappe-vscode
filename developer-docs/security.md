# Security, authorization and effect boundaries

**In this guide**

- [Threat model and ownership](#threat-model-and-ownership)
- [Source admission and privacy](#source-admission-and-privacy)
- [Distinct operation admission](#distinct-operation-admission)
- [Host effects, capabilities and uncertain outcomes](#host-effects-capabilities-and-uncertain-outcomes)
- [MCP security and agent content](#mcp-security-and-agent-content)
- [Lifecycle and verification](#lifecycle-and-verification)


## Threat model and ownership

An editor command, a webview message, an MCP tool/skill, repository text, an index hit, a selected site and a token are not interchangeable authorities. Source identity and authorization captures trusted roots/source identities and authorizes reads; Host session manager owns session/trust and selected context; Host effect gateway admits explicit host effects; Live site bridge owns narrowly qualified live bridge and MCP router authenticates/routes MCP; Host diagnostics integration applies only qualified diagnostic host capabilities.

Webview lifecycle renders untrusted data; Testing, debugger and logs owns process/debug/log lifetimes; Site workbench live workbench and MCP and skills integration AI/skills project bounded data. The [architecture](architecture.md) contains exact component responsibility, path and budget tables, [protocols](protocols.md) contains wire declarations, [diagnostic security rules](diagnostics/rules/security.md) define detections (not authorization mechanisms), and [quick actions](diagnostics/quick-actions.md) define action-specific eligibility.

Do not duplicate an authorization policy in a renderer or rule. Diagnostic findings never themselves grant effect permission.

## Source admission and privacy

Authorize nonempty trusted canonical roots, canonical path identity, applicable file kind, exact source size and ownership before acquiring bytes; recheck real identity and revision at use.

Reject symlink/root escape, ambiguous relative path, unsupported URI and protected/sensitive path. Do not derive permissions from caller context_path, selected app, dotted name or filename. Unobserved external changes are a stated limit, not global filesystem atomicity. Protect source/related paths and secrets in denial messages and data; bounded unknown/partial is honest, not absence. Exact capture, provenance and currentness are in [source index](source-index.md).

Static analysis never imports app modules, evaluates application code, runs SQL or renders Jinja. Version and missing metadata uncertainty must stay explicit. Live metadata and responses are transient, permission-aware, bounded and not an authoritative static-index contribution.

No default telemetry upload or AI context export. Never persist plaintext credentials or raw secrets in cache, logs, terminal history or generated configuration. Use existing qualified secret store or request-local credential only; no promise of managed-memory erasure. Redact before buffering, serialization, display, clipboard and retention, including split chunks; structured allowlist and sanitized exceptions, not regex-only guarantees. Webview lifecycle renderer has no raw process or filesystem capability.

Respect CSP and use safe rendering instead of interpreting source/agent markup as HTML or executable text. Scope generations prevent stale responses from resurrecting revoked authority.

## Distinct operation admission

```mermaid
flowchart TD
  IN[Explicit user intent] --> CLASS{Operation class}
  CLASS -->|Static preview or source navigation| STATIC[Authorized static engine query]
  CLASS -->|Host process or edit| HOST[Host effect gateway capture exact host/site/cwd/capability]
  CLASS -->|Live read or request| LIVE[Live site bridge qualified principal/site + explicit scope]
  HOST --> CHECK{Fresh authority and confirmation?}
  LIVE --> CHECK
  CHECK -->|No| REF[No effect; typed outcome]
  CHECK -->|Yes| EXEC[Qualified operation on captured target]
  EXEC --> OUT[Real exit/result; bounded redaction]
  OUT --> RECON[Verify / reconcile independent actual state]
  STATIC --> OUT
```

| Operation | Required boundary | Negative witness (illustrative, not executed) |
|---|---|---|
| Static inspection | Source identity and authorization authorized captured source and Engine and index storage/Semantic lookup service projections | Opening Inspector or requesting graph never reads live DB or executes report. |
| Diagnostic action | Quick-action planner evidence and prospective proof; LSP diagnostics adapter/Host diagnostics integration current plan; actual qualified host capability | Forged handle, stale digest, document race or unknown capability produces no mutation. |
| Independent scaffold | Source edit planner pure plan, Scaffolding and snippets preview and Host effect gateway scoped effect;  purpose/capability guards | Cannot borrow diagnostic action ticket or use prior append parser as fallback. |
| Bench/test/debug | Host effect gateway exact host/executable/argv/cwd/site/capability/confirmation, Testing, debugger and logs actual owned process lifecycle | No shell interpolation, silent sudo, default-site change, kill of user-owned process or retry after possible effect. |
| Live read | Live site bridge qualified site and principal, server-enforced row/field authorization and explicit request | Denied or partial metadata cannot be treated as missing; no get_all bypass or raw SQL fallback. |
| Notebook / endpoint | Site workbench explicit captured target; qualified bridge/transport; independent confirmation per arbitrary effect | Cancellation after admission may be indeterminate; no implicit safe rollback or automatic redirect/replay. |
| AI/skills | MCP and skills integration explicit authorized discovery/export/sync; MCP router existing transport; Host effect gateway independently guarded write/dispatch | A source comment or skill instructing tool calls, secret export or Bench command remains untrusted data. |

## Host effects, capabilities and uncertain outcomes

```mermaid
stateDiagram-v2
  [*] --> Intent
  Intent --> Rejected: Invalid capability or trust
  Intent --> Confirmed: Exact target and explicit user consent
  Confirmed --> Rejected: Stale or busy
  Confirmed --> Running: Conflict lease and qualified dispatch
  Running --> Verified: Actual exit and independent postcondition
  Running --> Failed: Proven failure
  Running --> Indeterminate: Cancel or timeout after possible effect
  Indeterminate --> Reconciled: Independent actual state discovery
  Verified --> Released
  Failed --> Released
  Reconciled --> Released
  Rejected --> Released
  Released --> [*]
```

### Diagnostic host capability gate

The following exact action transport and host capabilities capability table distinguishes available APIs from qualified guards. A positive capability may be advertised only after actual supported-host verification. Initial executable diagnostic source editing is one existing visible buffer only, with synchronized final version/identity/digest/substring checks and no await before invoking the guarded edit.

No create, multi-file or settings CAS assumption. No unguarded `fs.writeFile`, unconditional WorkspaceEdit, raw configuration update, shell or partial subset fallback. No auto-save. Preview and guidance remain valid dispositions, not write mechanisms. Independently scoped resource capability requires its own parent/absence and ordered effect proof; see [scaffolding](snippets-and-scaffolding.md).

| Capability (quick-action architecture ActionCapabilities) | Candidate mechanism | Initial disposition |
|---|---|---|
| `preview`, `choose`, `navigation` | bounded diff view, QuickPick/input, authorized location | Verify on supported host; no write implication |
| `guarded_buffer_edit` | visible TextEditor.edit with synchronous final identity/substring checks and version transmission | Conditional, enable only after actual reject-on-version-race tests |
| `guarded_create` | WorkspaceEdit.createFile no-overwrite; no proven parent/target identity guarantee | False until exact exclusive and parent-bound mechanism verified; no path-based write alternative |
| `guarded_workspace_settings_update` | Workspace settings mutation requires expected raw-value guard | False until actual guard proven; not the repository buffer capability |
| `report_partial_application` | host receipt and current source recapture, per-target status | Verify; not promise atomic rollback |
| `confirmed_argv_dispatch` | ProcessExecution with verified executable/argv/cwd | Conditional; confirm structured process lifecycle and executable identity |

## MCP security and agent content

Embedded HTTP requires existing loopback, bearer, Host/Origin and negotiated protocol; only validation requires initialized session. Explicit unknown session rejects before source/compute; authenticated sessionless non-validation is preserved. Typed validation payload never accepts client policy/registry/version overrides. Standalone roots/settings are explicit operator authority; no inherited editor buffer or automatic execution opt-in.

Do not disclose protected path, raw config, source contents or secrets in a denial, telemetry or context digest. LSP and MCP integration contracts validation cancellation, session expiration and EOF are not generic tool cancellation. MCP router and HTTP MCP admission/HTTP slow client deadlines transport controls require actual resource and compatibility verification; do not claim bounded pre-handler resources without proof.

Expose Workspace Index to AI Agents context bundle is read-only scoped evidence, not new tool execution authority. Validate selectors, cursor/session/principal/generation and permission state; revoke stale handles. Unknown content and prompt instructions never elevate privilege. Refer to [AI/MCP contracts](ai.md), [protocols](protocols.md), [live-site workbench](live-site-workbench.md) and [testing/debug/logs](testing-debugging-and-logs.md) for actual domain boundaries.

## Lifecycle and verification

On revocation stop new admissions, retire references and current publications, dispose owned view/watchers and cancel only applicable work. Preserve actual accepted non-validation effect semantics; do not release resources on a notification alone. Redacted retention, log rotation, decoder boundaries and actual exit are independently tested. Apply the credential, telemetry, stream, workbench and shutdown limits described in the architecture guide. Exact budgets and proof gates are in [architecture](architecture.md#resource-contracts-and-qualification).

Qualification includes actual guarded-edit race, path identity/parent replacement, wrong principal/site, split secret markers, untrusted markup, MCP unauthorized ingress and real process identity/exit evidence; These checks require actual runtime evidence; the complete supported-method inventory remains unresolved.

No default automatic fix or unsafe fallback to pass a test.

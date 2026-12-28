# API registry and diagnostic registry maintenance

## Registry ownership

The [API registry](registry.md) owns versioned semantic declarations, argument roles, Python and JavaScript methods, hooks, events and version deltas. The diagnostic registry owns canonical `FR-<CONCERN>-NNN` rules and their branch/evidence schemas. Historical `FRAPPE_*` names are not diagnostic aliases. Shared semantic facts resolve the callee, receiver, role, version and authorized source scope.

Add declarations using version-specific source and runtime evidence. Update every affected completion, navigation, hover, signature, semantic token and diagnostic consumer. Preserve removals, deprecation and version differences; registry absence alone does not establish an unavailable API. Do not reconstruct unsupported method inventories or add duplicate validators.

## Exact diagnostic registration contract

The following internal interface constructs and validates the diagnostic registry; it is not a public plugin API. Exact evidence schemas and ownership are in [diagnostic architecture](diagnostics/architecture.md) and [individual diagnostic guides](diagnostics/README.md). Rule module imports use neutral `models.py` types and `context.py` capability enum, never the live registry or runner; models use postponed annotations / TYPE_CHECKING and do not import higher layers. The 14 explicit declaration modules construct once per service composition.

Scope and role selection are declaration-owned. No parser in rule modules and no runtime plug-in discovery.

```python
class RuleRegistry:
    @classmethod
    def discover_builtin_rules(cls) -> "RuleRegistry": ...
    def register(self, spec: RuleSpec) -> None: ...
    def register_many(self, specs: Iterable[RuleSpec]) -> None: ...
    def register_module(self, module: ModuleType) -> None: ...
    def get(self, rule_id: str) -> RuleSpec | None: ...
    def all_rules(self) -> tuple[RuleSpec, ...]: ...
    def configurable_rule_ids(self) -> frozenset[str]: ...
    def default_policies(self) -> dict[str, RuleDefaultPolicy]: ...
    def all_upstream_selectors(self) -> frozenset[str]: ...
```

`RuleRegistry.discover_builtin_rules()` loads the 14 built-in category modules under `frappe_engine/diagnostics/rules/` (never workspace modules). Each module exports `RULES: tuple[RuleSpec, ...]` and registers into the OCP registry with duplicate-ID and duplicate-branch rejection.

Detect invalid catalogue before service is usable: duplicate canonical ID; duplicate branch within rule; malformed/unknown prefix or ordinal; missing callable/formatter; empty branches; unknown/duplicate capability; malformed or unexpected upstream selector; evidence schema mismatch; illegal mandatory flag. Runtime registry contains only canonical IDs, not legacy/requirement label lookup.

No silent registration overwrite; construction error prevents diagnostic service activation rather than falling back to old validator. The LSP and MCP adapters report sanitized construction errors to the host. Disabled settings do not remove declarations from the registry. Tests may inject a bounded synthetic registry with explicit test catalogue expectation; production build verifies approved complete canonical set.

One rule ID per function even if same common helper is shared; no per-rule parser or independently cached index.

## Version and policy maintenance

Verify method signatures, argument roles, availability, hook invocation, query and receiver semantics against pinned source and runtime evidence. Use the canonical rule, branch, evidence and provider identities: 73 rules enabled by default, including mandatory FR-SYS-001, and 14 opt-in. All 86 ordinary rules are configurable; mandatory syntax cannot be disabled or suppressed.

Keep 87 rules, 101 branches, 55 quick-action providers, and 50 unique upstream Semgrep selectors. Do not select actions from message strings. See [configuration](diagnostics/configuration.md), [quick actions](diagnostics/quick-actions.md) and [testing](diagnostics/testing.md).

Registry, parser, projection and build identity participate in cache validity and observation signatures. Retain exact semantic fields and provenance; remove fields only after independent consumer-equivalence tests. Registry changes invalidate affected results and cannot reuse stale proofs. See [source index](source-index.md).

## Contributor verification route

```mermaid
flowchart TD
    A[Exact source or version delta] --> B[Identify existing registry owner and affected consumers]
    B --> C{Within authorized scope?}
    C -->|No| D[Scoped change-control decision]
    C -->|Yes| E[Update one declaration or delta with exact evidence]
    E --> F[Registry completeness and negative lookup tests]
    F --> G[Real parser and rule parity tests]
    G --> H[Editor MCP and action regression proof]
    H --> I[Runtime certificate if applicable]
    I --> J[Doc and acceptance identity receipt]
```

Check immutable sorted enumeration, duplicate rejection, unknown identities, domain/role applicability, capability DAG, exact evidence schema and policy consistency. A negative lookup is not proof of absence with incomplete scope. Verify real native result, exact half-open ranges and negative/unknown dependency behavior; test upstream-only/native-only/both/neither where applicable. Retain the existing test identities for positive, negative and unknown source cases, hook bindings, targeted assertions, cache consumer equivalence and versioned registry behavior.

No silent replacement of historical assertions, no artificial duplicate branch or placeholder. See [verification and release](verification-and-release.md) for release evidence and [developer environment](environment.md) for bounded Git/Docker workflow.

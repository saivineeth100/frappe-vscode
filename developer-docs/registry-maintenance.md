# API registry and diagnostic registry maintenance

## Registry ownership

The [API registry](registry.md) owns versioned semantic declarations, argument roles, Python and JavaScript methods, hooks, events and version deltas. The diagnostic registry owns canonical `FR-<CONCERN>-NNN` rules and their branch/evidence schemas. Historical `FRAPPE_*` names are not diagnostic aliases. Shared semantic facts resolve the callee, receiver, role, version and authorized source scope.

Add declarations using version-specific source and runtime evidence. Update every affected completion, navigation, hover, signature, semantic token and diagnostic consumer. Preserve removals, deprecation and version differences; registry absence alone does not establish an unavailable API. Do not reconstruct unsupported method inventories or add duplicate validators.

## Exact diagnostic registration contract

The following internal interface constructs and validates the diagnostic registry; it is not a public plugin API. Exact evidence schemas and ownership are in [diagnostic architecture](diagnostics/architecture.md) and [individual diagnostic guides](diagnostics/README.md). Rule module imports use neutral `models.py` types and `context.py` capability enum, never the live registry or runner; models use postponed annotations / TYPE_CHECKING and do not import higher layers. The 14 explicit declaration modules construct once per service composition.

Scope and role selection are declaration-owned. No parser in rule modules and no runtime plug-in discovery.

```python
class RuleRegistry:
    def __init__(self, declarations: Iterable[RuleDeclaration], *,
                 capability_graph: CapabilityGraph) -> None: ...
    def get(self, rule_id: RuleId) -> RuleDeclaration: ...
    def all(self) -> tuple[RuleDeclaration, ...]: ...
    def branch(self, ref: BranchRef) -> RuleBranch: ...
    def for_domain(self, domain: SourceDomain) -> tuple[BranchRef, ...]: ...

def build_rule_registry(capability_graph: CapabilityGraph) -> RuleRegistry: ...
```

`CapabilityGraph` is the closed dependency graph for shared parser and analysis capabilities, not a separate dynamic registry. `get/branch` raise `KeyError` on unknown exact identity. `all()` returns sorted immutable tuple; domain indexes store sorted branch refs with no duplicate entries; selection composes eligible domains (e.g. hooks.py is Python AND HOOKS; JSON may contain EMBEDDED_JS; SUPPORTED is generic).

No unverified role inferred from text. `build_rule_registry` explicitly imports declaration tuples from the 14 approved modules and constructs once per service composition; no dynamic import of workspace modules.

Detect invalid catalogue before service is usable: duplicate canonical ID; duplicate branch within rule; malformed/unknown prefix or ordinal; duplicate function ownership; missing callable/formatter; empty branches; unknown/duplicate capability; malformed or unexpected upstream selector; unsupported/inconsistent domain-capability combination; evidence schema mismatch; illegal mandatory flag; incomplete coverage of catalogue; unknown or cyclic provider dependency. Runtime registry contains only canonical IDs, not legacy/requirement label lookup.

No silent registration overwrite; construction error prevents diagnostic service activation rather than falling back to old validator. The LSP and MCP adapters report sanitized construction errors to the host. Disabled settings do not remove declarations from the registry. Tests may inject a bounded synthetic registry with explicit test catalogue expectation; production build verifies approved complete canonical set.

One rule ID per function even if same common helper is shared; no per-rule parser or independently cached index.

## Version and policy maintenance

Verify method signatures, argument roles, availability, hook invocation, query and receiver semantics against pinned source and runtime evidence. Use the canonical rule, branch, evidence and provider identities: 74 rules enabled by default, including mandatory FR-SYS-001, and 12 opt-in. All 85 ordinary rules are configurable; mandatory syntax cannot be disabled or suppressed.

Keep 86 rules, 127 branches, 55 providers and 50 upstream selectors with 58 mappings. Do not select actions from message strings. See [configuration](diagnostics/configuration.md), [quick actions](diagnostics/quick-actions.md) and [testing](diagnostics/testing.md).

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

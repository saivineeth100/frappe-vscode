# Module registration rules (developer notes)

[Diagnostic architecture](../architecture.md) · [User docs](../../../docs/diagnostics/rules/modules.md)

Implemented in `python/frappe_engine/diagnostics/rules/modules.py` (auto-discovered OCP category exporting `RULES`).

## FR-MOD-001

- Branch: `json-module-registration` (`SourceDomain.JSON`, capabilities `JSON`, `SOURCE_MAP`).
- Default policy: `WARNING`, enabled.
- Lookup port: `ctx.lookup.get_app_modules(app_id, source_kind="modules_txt")`.
- Abstains (`BranchState.UNAVAILABLE`) when `modules.txt` is absent or index coverage is unknown.

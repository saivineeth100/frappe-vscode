# Custom bench commands rules (`FR-CMD-*`)

[Developer diagnostics guide](../README.md) · [Quick actions](../quick-actions.md)

## FR-CMD-001

- **Default policy:** Enabled, `WARNING`
- **Branch:** `python-commands-export` (`SourceDomain.PYTHON`, capability `PYTHON`, 0 upstream selectors)
- **Module:** `python/frappe_engine/diagnostics/rules/commands.py`
- **Shared parser:** `python/frappe_engine/click_commands.py` (pure stdlib, zero I/O)
- **Evidence schema:** `command`, `reason` (`unexported_bench_command`), `target` (function name)
- **Quick fix:** [`frappe.fix.export-bench-command`](../quick-actions.md#export-bench-command)

Checks `commands.py`, `commands/__init__.py`, and any `commands/*.py` file declaring a top-level `commands = [...]` assignment. Reports top-level `@click.command` / `@click.group` definitions omitted from `commands = [...]` and not attached to a local or external group. Helper submodules under `commands/` without a `commands` list return `NOT_APPLICABLE` to avoid false positives when re-exported from `commands/__init__.py`.

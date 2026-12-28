# Custom bench commands diagnostics

[User diagnostics guide](../README.md) · [Quick actions](../quick-actions.md)

## FR-CMD-001

**Severity:** Warning (enabled by default)

Flags a top-level `@click.command` or `@click.group` defined in `commands.py` or `commands/__init__.py` (or any `commands/` module declaring a `commands = [...]` list) that is not exported in `commands = [...]` and not attached to a group via `@group.command`, `@group.group`, or `group.add_command(...)`.

Per Frappe's custom bench command contract (`bench_custom_cmd.md`), `bench` discovers top-level commands only when they are exported via the module-level `commands` list. Subcommands and helper submodules without a `commands` list are not flagged.

**Quick fix:** [`frappe.fix.export-bench-command`](../quick-actions.md#export-bench-command) - adds the command function name to `commands = [...]` (or creates the list if missing).

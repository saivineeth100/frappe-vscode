"""Unit tests for pure-AST Click command discovery & parameter extraction."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.click_commands import (
    ClickCommandKind,
    ClickParamKind,
    ClickParamTypeKind,
    CommandOrigin,
    collect_click_command_specs,
    collect_exported_command_names,
    format_click_command_hover_markdown,
    is_click_or_bench_command_node,
)


class TestClickCommandsAst(unittest.TestCase):
    def test_basic_command_and_default_name_conversion(self) -> None:
        source = (
            "import click\n\n"
            "@click.command()\n"
            "@click.argument('state', type=click.Choice(['on', 'off'], case_sensitive=False))\n"
            "def set_flags(state):\n"
            '    """Set custom flags."""\n'
            "    pass\n\n"
            "commands = [set_flags]\n"
        )
        specs = collect_click_command_specs("demo_app/commands.py", source)
        self.assertEqual(len(specs), 1)
        cmd = specs[0]
        self.assertEqual(cmd.kind, ClickCommandKind.COMMAND)
        self.assertEqual(cmd.func_name, "set_flags")
        self.assertEqual(cmd.name, "set-flags")
        self.assertEqual(cmd.command_path, ("set-flags",))
        self.assertEqual(cmd.help, "Set custom flags.")
        self.assertTrue(cmd.is_exported)
        self.assertTrue(cmd.has_commands_list)
        self.assertFalse(cmd.is_subcommand)
        self.assertFalse(cmd.uses_site_context)
        self.assertEqual(len(cmd.params), 1)
        arg = cmd.params[0]
        self.assertEqual(arg.kind, ClickParamKind.ARGUMENT)
        self.assertEqual(arg.name, "state")
        self.assertTrue(arg.required)
        self.assertEqual(arg.type_spec.kind, ClickParamTypeKind.CHOICE)
        self.assertEqual(arg.type_spec.choices, ("on", "off"))
        self.assertFalse(arg.type_spec.case_sensitive)

    def test_groups_nested_subcommands_add_command_and_external_groups(self) -> None:
        source = (
            "import click\n"
            "from frappe.commands import site_commands\n\n"
            "@click.group('tools', invoke_without_command=True)\n"
            "def tools():\n"
            "    pass\n\n"
            "@tools.command('lint-all')\n"
            "def lint_all():\n"
            "    pass\n\n"
            "@tools.group('sub')\n"
            "def sub_grp():\n"
            "    pass\n\n"
            "@sub_grp.command('deep')\n"
            "def deep_cmd():\n"
            "    pass\n\n"
            "@click.command('attached-name')\n"
            "def attached():\n"
            "    pass\n\n"
            "tools.add_command(attached, name='renamed')\n\n"
            "@site_commands.command('ext-cmd')\n"
            "def ext_cmd():\n"
            "    pass\n\n"
            "commands = [tools]\n"
        )
        specs = {s.func_name: s for s in collect_click_command_specs("demo_app/commands/__init__.py", source)}
        self.assertEqual(set(specs), {"tools", "lint_all", "sub_grp", "deep_cmd", "attached", "ext_cmd"})

        self.assertEqual(specs["tools"].command_path, ("tools",))
        self.assertTrue(specs["tools"].is_exported)
        self.assertEqual(specs["tools"].kind, ClickCommandKind.GROUP)

        self.assertEqual(specs["lint_all"].command_path, ("tools", "lint-all"))
        self.assertTrue(specs["lint_all"].is_subcommand)
        self.assertFalse(specs["lint_all"].parent_group_external)

        self.assertEqual(specs["deep_cmd"].command_path, ("tools", "sub", "deep"))
        self.assertTrue(specs["deep_cmd"].is_subcommand)

        self.assertEqual(specs["attached"].command_path, ("tools", "renamed"))
        self.assertTrue(specs["attached"].is_subcommand)

        self.assertEqual(specs["ext_cmd"].command_path, ("ext-cmd",))
        self.assertTrue(specs["ext_cmd"].is_subcommand)
        self.assertTrue(specs["ext_cmd"].parent_group_external)
        self.assertEqual(specs["ext_cmd"].parent_group_name, "site_commands")

    def test_aliases_context_decorators_and_site_detection(self) -> None:
        source = (
            "import click as c\n"
            "from click import option as opt, Choice as Ch, IntRange as IR\n"
            "from frappe.commands import pass_context, get_site\n\n"
            "@c.command('sync')\n"
            "@pass_context\n"
            "@c.pass_obj\n"
            "@opt('--mode', type=Ch(['full', 'delta']), default='delta')\n"
            "@opt('--workers', type=IR(1, 16, min_open=False, max_open=True, clamp=True), default=4)\n"
            "def sync(ctx, obj, mode, workers):\n"
            "    site = get_site(ctx)\n"
            "    return site\n\n"
            "commands = [sync]\n"
        )
        specs = collect_click_command_specs("demo_app/commands.py", source)
        self.assertEqual(len(specs), 1)
        cmd = specs[0]
        self.assertTrue(cmd.uses_site_context)
        # Context decorators are excluded from user parameters; bottom-to-top Click order preserved
        self.assertEqual([p.name for p in cmd.params], ["workers", "mode"])
        workers, mode = cmd.params
        self.assertEqual(workers.type_spec.kind, ClickParamTypeKind.INT_RANGE)
        self.assertEqual(workers.type_spec.min_value, 1)
        self.assertEqual(workers.type_spec.max_value, 16)
        self.assertFalse(workers.type_spec.min_open)
        self.assertTrue(workers.type_spec.max_open)
        self.assertTrue(workers.type_spec.clamp)
        self.assertEqual(workers.default, "4")
        self.assertEqual(mode.type_spec.kind, ClickParamTypeKind.CHOICE)
        self.assertEqual(mode.type_spec.choices, ("full", "delta"))

    def test_all_option_shortcuts_and_modifiers(self) -> None:
        source = (
            "import click\n\n"
            "@click.command('deploy', help='Deploy app', hidden=True, deprecated=True)\n"
            "@click.option('--dry-run/--no-dry-run', default=True, help='Preview only')\n"
            "@click.option('--upper', 'transform', flag_value='upper', default=True)\n"
            "@click.option('--lower', 'transform', flag_value='lower')\n"
            "@click.option('-t', '--tag', multiple=True, metavar='TAG', envvar=['APP_TAG', 'TAG'])\n"
            "@click.option('-v', '--verbose', count=True)\n"
            "@click.option('--pair', nargs=2, type=click.Tuple([str, int]))\n"
            "@click.option('--token', prompt='API Token', hide_input=True, confirmation_prompt=True)\n"
            "@click.option('--dyn', type=click.Choice(get_items()), default=compute_default, callback=validate_dyn)\n"
            "@click.password_option('--db-pass', help='DB Password')\n"
            "@click.confirmation_option(prompt='Are you sure?')\n"
            "@click.version_option('1.2.3', '--ver')\n"
            "@click.help_option('-h', '--help')\n"
            "def deploy(**kwargs):\n"
            "    pass\n\n"
            "commands = [deploy]\n"
        )
        cmd = collect_click_command_specs("demo_app/commands.py", source)[0]
        self.assertEqual(cmd.help, "Deploy app")
        self.assertTrue(cmd.hidden)
        self.assertTrue(cmd.deprecated)
        self.assertTrue(cmd.has_version_option)
        self.assertEqual(cmd.version_flags, ("--ver",))
        self.assertEqual(cmd.help_flags, ("-h", "--help"))

        by_decl = {p.primary_flag or p.name: p for p in cmd.params}
        self.assertIn("--dry-run", by_decl)
        dry = by_decl["--dry-run"]
        self.assertTrue(dry.is_flag)
        self.assertEqual(dry.secondary_flag, "--no-dry-run")
        self.assertEqual(dry.default, "True")

        upper = by_decl["--upper"]
        lower = by_decl["--lower"]
        self.assertEqual(upper.name, "transform")
        self.assertEqual(upper.flag_value, "upper")
        self.assertEqual(lower.name, "transform")
        self.assertEqual(lower.flag_value, "lower")

        tag = by_decl["--tag"]
        self.assertTrue(tag.multiple)
        self.assertEqual(tag.metavar, "TAG")
        self.assertEqual(tag.envvar, ("APP_TAG", "TAG"))

        verb = by_decl["--verbose"]
        self.assertTrue(verb.count)

        pair = by_decl["--pair"]
        self.assertEqual(pair.nargs, 2)
        self.assertEqual(pair.type_spec.kind, ClickParamTypeKind.TUPLE)
        self.assertEqual([t.kind for t in pair.type_spec.tuple_types], [ClickParamTypeKind.STRING, ClickParamTypeKind.INT])

        tok = by_decl["--token"]
        self.assertTrue(tok.prompt)
        self.assertEqual(tok.prompt_text, "API Token")
        self.assertTrue(tok.hide_input)
        self.assertTrue(tok.confirmation_prompt)

        dyn = by_decl["--dyn"]
        self.assertEqual(dyn.type_spec.kind, ClickParamTypeKind.CHOICE)
        self.assertTrue(dyn.type_spec.is_dynamic)
        self.assertTrue(dyn.default_is_dynamic)
        self.assertIsNotNone(dyn.callback_expr)

        db_pass = by_decl["--db-pass"]
        self.assertEqual(db_pass.kind, ClickParamKind.PASSWORD_OPTION)
        self.assertTrue(db_pass.hide_input)
        self.assertTrue(db_pass.confirmation_prompt)

        confirm = by_decl["--yes"]
        self.assertEqual(confirm.kind, ClickParamKind.CONFIRMATION_OPTION)
        self.assertTrue(confirm.is_flag)

    def test_all_remaining_param_types(self) -> None:
        source = (
            "import click\n\n"
            "@click.command('types')\n"
            "@click.option('--s', type=click.STRING)\n"
            "@click.option('--i', type=int)\n"
            "@click.option('--f', type=float)\n"
            "@click.option('--fr', type=click.FloatRange(0.5, 2.5))\n"
            "@click.option('--b', type=click.BOOL)\n"
            "@click.option('--u', type=click.UUID)\n"
            "@click.option('--d', type=click.DateTime(formats=['%Y-%m-%d']))\n"
            "@click.option('--p', type=click.Path(exists=True, file_okay=True, dir_okay=False))\n"
            "@click.option('--file', type=click.File('w'))\n"
            "@click.option('--c', type=MyCustomType())\n"
            "@click.argument('files', nargs=-1)\n"
            "def types(**kwargs):\n"
            "    pass\n"
        )
        cmd = collect_click_command_specs("demo_app/commands.py", source)[0]
        by_name = {p.name: p for p in cmd.params}
        self.assertEqual(by_name["s"].type_spec.kind, ClickParamTypeKind.STRING)
        self.assertEqual(by_name["i"].type_spec.kind, ClickParamTypeKind.INT)
        self.assertEqual(by_name["f"].type_spec.kind, ClickParamTypeKind.FLOAT)
        self.assertEqual(by_name["fr"].type_spec.kind, ClickParamTypeKind.FLOAT_RANGE)
        self.assertEqual(by_name["fr"].type_spec.min_value, 0.5)
        self.assertEqual(by_name["fr"].type_spec.max_value, 2.5)
        self.assertEqual(by_name["b"].type_spec.kind, ClickParamTypeKind.BOOL)
        self.assertEqual(by_name["u"].type_spec.kind, ClickParamTypeKind.UUID)
        self.assertEqual(by_name["d"].type_spec.kind, ClickParamTypeKind.DATE_TIME)
        self.assertEqual(by_name["d"].type_spec.formats, ("%Y-%m-%d",))
        self.assertEqual(by_name["p"].type_spec.kind, ClickParamTypeKind.PATH)
        self.assertTrue(by_name["p"].type_spec.path_exists)
        self.assertTrue(by_name["p"].type_spec.file_okay)
        self.assertFalse(by_name["p"].type_spec.dir_okay)
        self.assertEqual(by_name["file"].type_spec.kind, ClickParamTypeKind.FILE)
        self.assertEqual(by_name["file"].type_spec.file_mode, "w")
        self.assertEqual(by_name["c"].type_spec.kind, ClickParamTypeKind.CUSTOM)
        self.assertTrue(by_name["c"].type_spec.is_dynamic)
        self.assertEqual(by_name["files"].nargs, -1)
        self.assertFalse(by_name["files"].required)

    def test_unexported_and_syntax_error_and_non_click_safety(self) -> None:
        self.assertEqual(collect_click_command_specs("demo_app/commands.py", "def broken(:\n"), ())

        source = (
            "import click\n\n"
            "@click.command('orphan')\n"
            "def orphan():\n"
            "    pass\n\n"
            "def helper():\n"
            "    return 42\n"
        )
        specs = collect_click_command_specs("demo_app/commands.py", source)
        self.assertEqual([s.func_name for s in specs], ["orphan"])
        self.assertFalse(specs[0].is_exported)
        self.assertFalse(specs[0].has_commands_list)

        import ast

        tree = ast.parse(source)
        fn_orphan, fn_helper = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        self.assertTrue(is_click_or_bench_command_node(fn_orphan, file_path="demo_app/commands.py", tree=tree))
        self.assertFalse(is_click_or_bench_command_node(fn_helper, file_path="demo_app/commands.py", tree=tree))

    def test_zero_io_or_transport_imports(self) -> None:
        import ast

        mod_path = pathlib.Path(__file__).resolve().parents[2] / "frappe_engine" / "click_commands.py"
        if not mod_path.is_file():
            self.fail("click_commands.py not created yet")
        forbidden = {
            "sqlite3",
            "os",
            "shutil",
            "subprocess",
            "socket",
            "http",
            "urllib",
            "pygls",
            "lsprotocol",
            "storage",
            "click",
            "frappe",
            "frappe_vscode",
        }
        tree = ast.parse(mod_path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn(alias.name.split(".")[0], forbidden)
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotIn(node.module.split(".")[0], forbidden)

    def test_export_patterns_concat_starred_get_commands_and_add_command(self) -> None:
        import ast

        # 1. Concatenation + starred unpacking + dotted submodule attributes
        src_concat = (
            "from . import site, utils\n"
            "commands = [*base_cmds, alpha] + site.commands + utils.commands\n"
        )
        has_list, exported = collect_exported_command_names(ast.parse(src_concat), "demo/commands/__init__.py")
        self.assertTrue(has_list)
        self.assertTrue({"base_cmds", "alpha", "site.commands", "utils.commands"}.issubset(exported))

        # 2. Frappe's `commands = get_commands()` wrapper pattern
        src_fn = (
            "def get_commands():\n"
            "    from .site import commands as site_commands\n"
            "    from .utils import commands as utils_commands\n"
            "    all_commands = site_commands + utils_commands\n"
            "    return all_commands\n\n"
            "commands = get_commands()\n"
        )
        has_list, exported = collect_exported_command_names(ast.parse(src_fn), "frappe/commands/__init__.py")
        self.assertTrue(has_list)
        self.assertTrue({"site_commands", "utils_commands"}.issubset(exported))

        # 3. frappe/bench `bench_command.add_command(...)` pattern
        src_bench = (
            "import click\n\n"
            "@click.group()\n"
            "def bench_command():\n"
            "    pass\n\n"
            "from bench.commands.make import init, get_app\n"
            "bench_command.add_command(init)\n"
            "bench_command.add_command(get_app)\n"
        )
        has_list, exported = collect_exported_command_names(ast.parse(src_bench), "bench/commands/__init__.py")
        self.assertTrue(has_list)
        self.assertEqual(exported, {"init", "get_app"})

    def test_bench_cli_registry_is_versioned_and_complete(self) -> None:
        from frappe_engine.registry.bench_cli import (
            BENCH_CLI_COMMANDS,
            BENCH_CLI_VERSION,
        )

        self.assertEqual(CommandOrigin.BENCH_CLI.value, "bench_cli")
        self.assertEqual(CommandOrigin.INSTALLED.value, "installed")
        self.assertEqual(CommandOrigin.CUSTOM.value, "custom")
        self.assertEqual(BENCH_CLI_VERSION, "5.31.1")
        names = {spec.name for spec in BENCH_CLI_COMMANDS}
        for expected in (
            "init",
            "start",
            "restart",
            "update",
            "get-app",
            "remove-app",
            "setup",
            "config",
            "install",
            "completions",
            "remote-urls",
            "socketio",
        ):
            self.assertIn(expected, names)
        self.assertNotIn("frappe-spec-collector", names)
        self.assertTrue(all(spec.is_exported for spec in BENCH_CLI_COMMANDS if not spec.is_subcommand))

    def test_format_click_command_hover_markdown_orders_required_first(self) -> None:
        source = (
            "import click\n"
            "from frappe.commands import pass_context\n\n"
            "@click.command('sync-items')\n"
            "@click.option('--dry-run', is_flag=True, help='Preview only')\n"
            "@click.argument('source_name')\n"
            "@pass_context\n"
            "def sync_items(context, source_name, dry_run=False):\n"
            '    """Sync items from source."""\n'
            "    pass\n\n"
            "commands = [sync_items]\n"
        )
        spec = collect_click_command_specs("demo_app/commands.py", source)[0]
        md = format_click_command_hover_markdown(spec, origin="custom")
        self.assertIn("### Bench Command: `bench sync-items`", md)
        self.assertIn("Custom", md)
        self.assertIn("Exported", md)
        self.assertIn("Uses `--site` context", md)
        self.assertIn("Sync items from source.", md)
        self.assertLess(md.index("`<source_name>`"), md.index("`--dry-run`"))
        self.assertIn("```bash\nbench [--site <site>] sync-items <source_name> [options]\n```", md)


if __name__ == "__main__":
    unittest.main()

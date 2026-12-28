"""Unit tests for FR-CMD-001 (unexported custom bench command) & frappe.fix.export-bench-command."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.fixes import ActionRisk, FixContext, FixRegistry
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text
from frappe_engine.spans import SourceMap


def _validate(rel_path: str, text: str):
    src = AnalysisSource(
        canonical_path=f"/bench/apps/demo_app/{rel_path}",
        origin="live_editor",
        language=SourceLanguage.PYTHON,
        text=text,
        revision=BufferRevision(1, 1, 1, digest_source_text(text)),
        source_generation=1,
    )
    svc = ValidationService()
    res = svc.validate(ValidationRequest(source=src, app_name="demo_app", rel_path=rel_path))
    return src, res


def _apply_edit(text: str, plan) -> str:
    edits = sorted(plan.edit.text_edits, key=lambda e: (e.span.start, e.span.end), reverse=True)
    out = text
    for edit in edits:
        out = out[: edit.span.start] + edit.new_text + out[edit.span.end :]
    return out


class TestCommandsDiagnosticAndFix(unittest.TestCase):
    def test_flags_unexported_command_in_commands_py(self) -> None:
        text = (
            "import click\n\n"
            "@click.command('kept')\n"
            "def kept():\n"
            "    pass\n\n"
            "@click.command('orphan')\n"
            "def orphan():\n"
            "    pass\n\n"
            "commands = [kept]\n"
        )
        _, res = _validate("demo_app/commands.py", text)
        cmd_findings = [f for f in res.findings if f.rule_id == "FR-CMD-001"]
        self.assertEqual(len(cmd_findings), 1)
        fields = {ef.name: ef.value for ef in cmd_findings[0].evidence[0].fields}
        self.assertEqual(fields.get("target"), "orphan")
        self.assertEqual(fields.get("command"), "orphan")

    def test_flags_in_commands_init_and_skips_submodule_without_list(self) -> None:
        text = (
            "import click\n\n"
            "@click.command('solo')\n"
            "def solo():\n"
            "    pass\n"
        )
        _, init_res = _validate("demo_app/commands/__init__.py", text)
        self.assertEqual(len([f for f in init_res.findings if f.rule_id == "FR-CMD-001"]), 1)

        # Helper submodule under commands/ with no `commands = [...]` list must NOT trigger false positive.
        _, sub_res = _validate("demo_app/commands/sub.py", text)
        self.assertEqual(len([f for f in sub_res.findings if f.rule_id == "FR-CMD-001"]), 0)

        # Outside commands.py / commands/, no FR-CMD-001.
        _, other_res = _validate("demo_app/api.py", text)
        self.assertEqual(len([f for f in other_res.findings if f.rule_id == "FR-CMD-001"]), 0)

    def test_does_not_flag_subcommands_or_add_command(self) -> None:
        text = (
            "import click\n\n"
            "@click.group()\n"
            "def tools():\n"
            "    pass\n\n"
            "@tools.command('sub')\n"
            "def sub_cmd():\n"
            "    pass\n\n"
            "@click.command('attached')\n"
            "def attached():\n"
            "    pass\n\n"
            "tools.add_command(attached)\n\n"
            "commands = [tools]\n"
        )
        _, res = _validate("demo_app/commands.py", text)
        self.assertEqual([f for f in res.findings if f.rule_id == "FR-CMD-001"], [])

    def test_quick_fix_appends_to_list_tuple_or_creates_commands_list(self) -> None:
        reg = FixRegistry.discover_builtin_providers()
        spec = reg.get("frappe.fix.export-bench-command")
        self.assertIsNotNone(spec)
        self.assertEqual(spec.risk, ActionRisk.SAFE_LOCAL)
        self.assertFalse(spec.fix_all_eligible)

        # 1. Single-line list
        src_list = (
            "import click\n\n"
            "@click.command('a')\ndef a(): pass\n\n"
            "@click.command('b')\ndef b(): pass\n\n"
            "commands = [a]\n"
        )
        src, res = _validate("demo_app/commands.py", src_list)
        finding = [f for f in res.findings if f.rule_id == "FR-CMD-001"][0]
        plan = spec.planner(FixContext(finding=finding, source=src, source_map=SourceMap(src_list)))
        self.assertIsNotNone(plan)
        self.assertEqual(_apply_edit(src_list, plan), src_list.replace("commands = [a]", "commands = [a, b]"))

        # 2. Multi-line list
        src_multi = (
            "import click\n\n"
            "@click.command('a')\ndef a(): pass\n\n"
            "@click.command('b')\ndef b(): pass\n\n"
            "commands = [\n    a,\n]\n"
        )
        src, res = _validate("demo_app/commands.py", src_multi)
        finding = [f for f in res.findings if f.rule_id == "FR-CMD-001"][0]
        plan = spec.planner(FixContext(finding=finding, source=src, source_map=SourceMap(src_multi)))
        self.assertIsNotNone(plan)
        updated = _apply_edit(src_multi, plan)
        self.assertIn("    a,\n    b,\n]", updated)

        # 3. Missing commands = [...] list
        src_missing = "import click\n\n@click.command('b')\ndef b(): pass\n"
        src, res = _validate("demo_app/commands.py", src_missing)
        finding = [f for f in res.findings if f.rule_id == "FR-CMD-001"][0]
        plan = spec.planner(FixContext(finding=finding, source=src, source_map=SourceMap(src_missing)))
        self.assertIsNotNone(plan)
        updated = _apply_edit(src_missing, plan)
        self.assertTrue(updated.endswith("commands = [b]\n"))


if __name__ == "__main__":
    unittest.main()

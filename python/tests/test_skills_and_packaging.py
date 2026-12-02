"""Tests for bundled Agent Skills frontmatter, package.json contributions, and .vscodeignore."""

from __future__ import annotations

import json
import pathlib
import re
import unittest

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent.parent


def _parse_yaml_frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", text)
    if not m:
        return {}
    out: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


class TestSkillsAndPackaging(unittest.TestCase):
    """Verify bundled Agent Skills and VS Code manifest contribution integrity."""

    def test_package_json_chat_skills_and_instructions_exist(self) -> None:
        pkg = json.loads((ROOT_DIR / "package.json").read_text(encoding="utf-8"))
        contributes = pkg["contributes"]

        instructions = contributes.get("chatInstructions") or []
        self.assertEqual(len(instructions), 1)
        for entry in instructions:
            self.assertEqual(entry.get("when"), "frappe-vscode.isBenchWorkspace")
            target = ROOT_DIR / entry["path"]
            self.assertTrue(target.is_file(), f"Missing instruction file: {target}")
            fm = _parse_yaml_frontmatter(target.read_text(encoding="utf-8"))
            self.assertTrue(fm.get("name"))
            self.assertTrue(fm.get("description"))

        skills = contributes.get("chatSkills") or []
        self.assertEqual(len(skills), 5)
        for entry in skills:
            self.assertEqual(entry.get("when"), "frappe-vscode.isBenchWorkspace")
            skill_file = ROOT_DIR / entry["path"]
            self.assertTrue(skill_file.is_file(), f"Missing SKILL.md: {skill_file}")
            self.assertEqual(skill_file.name, "SKILL.md")
            fm = _parse_yaml_frontmatter(skill_file.read_text(encoding="utf-8"))
            # Agent Skills spec: parent folder name must match frontmatter name
            self.assertEqual(fm.get("name"), skill_file.parent.name)
            self.assertTrue(fm.get("description"))

    def test_vscodeignore_keeps_skills_and_excludes_newplan(self) -> None:
        ignore_lines = {
            line.strip()
            for line in (ROOT_DIR / ".vscodeignore").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        self.assertIn("newplan/**", ignore_lines)
        self.assertFalse(any(line.startswith("skills") for line in ignore_lines))

    def test_activation_events_and_dependabot_hygiene(self) -> None:
        pkg = json.loads((ROOT_DIR / "package.json").read_text(encoding="utf-8"))
        events = set(pkg.get("activationEvents") or [])
        self.assertNotIn("onLanguage:python", events)
        self.assertNotIn("onLanguage:javascript", events)
        self.assertNotIn("workspaceContains:*.py", events)
        self.assertIn("workspaceContains:sites/apps.txt", events)
        self.assertTrue((ROOT_DIR / ".github" / "dependabot.yml").is_file())
        self.assertFalse((ROOT_DIR / ".github" / "dependabot_.yml").exists())


if __name__ == "__main__":
    unittest.main()

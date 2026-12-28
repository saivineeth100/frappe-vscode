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

    def test_ci_never_publishes_and_release_only_on_tags(self) -> None:
        ci_text = (ROOT_DIR / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertNotIn("vsce publish", ci_text)
        self.assertNotIn("vsce-publish", ci_text)
        self.assertNotIn("VSCE_PAT", ci_text)

        release_text = (ROOT_DIR / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertNotIn("pull_request:", release_text)
        self.assertNotIn("branches:", release_text)
        self.assertIn("- 'tag-*'", release_text)
        self.assertIn('npx vsce package --target "${{ matrix.target }}"', release_text)
        self.assertIn('publish --oidc --packagePath "${vsix}"', release_text)
        for target in ("linux-x64", "linux-arm64", "darwin-arm64", "darwin-x64", "win32-x64", "win32-arm64"):
            self.assertIn(f"target: {target}", release_text)
        self.assertIn("--pre-release", release_text)
        self.assertIn("id-token: write", release_text)
        self.assertNotIn("VSCE_PAT", release_text)

        match = re.search(r"\[\[ ! \"\$\{TAG\}\" =~ (\^[^ ]+\$) \]\]", release_text)
        self.assertIsNotNone(match, "release.yml must strictly validate release tag format")
        tag_regex = re.compile(match.group(1))
        for valid, expected_ver, expected_channel in [
            ("tag-0.0.2", "0.0.2", None),
            ("tag-v0.0.2", "0.0.2", None),
            ("tag-1.2.3-prerelease", "1.2.3", "prerelease"),
            ("tag-v1.2.3-beta", "1.2.3", "beta"),
        ]:
            m = tag_regex.match(valid)
            self.assertIsNotNone(m, f"Expected tag {valid!r} to match")
            self.assertEqual(m.group(1), expected_ver)
            self.assertEqual(m.group(3), expected_channel)
        for invalid in ["v0.0.2", "0.0.2", "tag-foo", "tag-0.0.2-alpha", "tag-0.0.2-rc1"]:
            self.assertIsNone(tag_regex.match(invalid), f"Expected tag {invalid!r} to be rejected")

    def test_restart_command_and_debug_sourcemap_config(self) -> None:
        pkg = json.loads((ROOT_DIR / "package.json").read_text(encoding="utf-8"))
        commands = {cmd["command"]: cmd for cmd in pkg["contributes"].get("commands") or []}
        self.assertIn("frappe-vscode.restart", commands)
        self.assertEqual(commands["frappe-vscode.restart"]["title"], "Extension: Restart Language Server")
        self.assertEqual(commands["frappe-vscode.restart"]["category"], "Frappe")

        webpack_cfg = (ROOT_DIR / "webpack.config.js").read_text(encoding="utf-8")
        self.assertIn("devtoolModuleFilenameTemplate", webpack_cfg)
        self.assertIn("../[resource-path]", webpack_cfg)


if __name__ == "__main__":
    unittest.main()

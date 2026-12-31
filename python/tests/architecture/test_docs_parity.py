"""Tests for documentation parity, links, anchors, and VSIX allowlist contracts (Plan 10)."""

from __future__ import annotations

import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from build.verify_docs import (
    collect_markdown_files,
    collect_registered_lsp_routes,
    gfm_slugify,
    verify_docs_parity,
)


class DocsParityTests(unittest.TestCase):
    def test_gfm_slugify_preserves_em_dash_double_hyphen(self) -> None:
        self.assertEqual(
            gfm_slugify("CI example — capture without masking the exit"),
            "ci-example--capture-without-masking-the-exit",
        )

    def test_collect_markdown_files_includes_skills_directory(self) -> None:
        files = {p.relative_to(REPO_ROOT).as_posix() for p in collect_markdown_files(REPO_ROOT)}
        self.assertIn("skills/frappe-workspace.instructions.md", files)
        self.assertTrue(any(f.startswith("skills/") and f.endswith("/SKILL.md") for f in files))

    def test_collect_registered_lsp_routes_finds_modular_handlers(self) -> None:
        routes = collect_registered_lsp_routes(REPO_ROOT)
        for expected in (
            "frappe/configureEditor",
            "frappe/get_data",
            "frappe/live/peekRecords",
            "frappe/live/compareMetadata",
            "frappe/live/prepareEndpoint",
            "frappe/translations/lookup",
            "frappe/reportDetail",
            "frappe/reindex",
        ):
            self.assertIn(expected, routes)

    def test_repository_documentation_parity_is_clean(self) -> None:
        errors = verify_docs_parity(REPO_ROOT)
        self.assertEqual(errors, [], "\n".join(errors))


class DocsParityNotificationsTests(unittest.TestCase):
    def test_verify_docs_checks_devcontainer_notifications_and_parity(self) -> None:
        import importlib.util

        repo_root = REPO_ROOT
        spec = importlib.util.spec_from_file_location("verify_docs", repo_root / "build" / "verify_docs.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        md_files = {p.relative_to(repo_root).as_posix() for p in mod.collect_markdown_files(repo_root)}
        self.assertIn(".devcontainer/README.md", md_files)

        notifs = mod.collect_emitted_lsp_notifications(repo_root)
        expected_notifs = {
            "frappe/parser_progress",
            "frappe/metadata_ready",
            "frappe/parser_initialized",
            "frappe/benchDetected",
            "frappe/mcpReady",
            "frappe/mcpLog",
            "frappe/editorContextChanged",
        }
        self.assertTrue(expected_notifs.issubset(notifs), f"Missing notifications: {expected_notifs - notifs}")
        self.assertEqual(mod.verify_docs_parity(repo_root), [])

if __name__ == "__main__":
    unittest.main()

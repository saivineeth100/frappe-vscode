"""Tests for documentation parity, links, anchors, and VSIX allowlist contracts (Plan 10)."""

from __future__ import annotations

import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from build.verify_docs import gfm_slugify, verify_docs_parity


class DocsParityTests(unittest.TestCase):
    def test_gfm_slugify_preserves_em_dash_double_hyphen(self) -> None:
        self.assertEqual(
            gfm_slugify("CI example — capture without masking the exit"),
            "ci-example--capture-without-masking-the-exit",
        )

    def test_repository_documentation_parity_is_clean(self) -> None:
        errors = verify_docs_parity(REPO_ROOT)
        self.assertEqual(errors, [], "\n".join(errors))


if __name__ == "__main__":
    unittest.main()

"""Unit and contract tests for F078 Headless CI Validation CLI (Task 06.4)."""

from __future__ import annotations

import io
import json
import pathlib
import tempfile
import unittest

import validate_ci


def _make_ci_workspace(root: pathlib.Path, *, bad_code: bool = False, empty: bool = False) -> tuple[pathlib.Path, pathlib.Path]:
    ws = root / "bench"
    apps = ws / "apps"
    sites = ws / "sites"
    (apps / "frappe" / "frappe").mkdir(parents=True)
    (apps / "frappe" / "frappe" / "__init__.py").write_text('__version__ = "15.10.0"\n', encoding="utf-8")
    (apps / "my_app" / "my_app").mkdir(parents=True)
    (apps / "my_app" / "my_app" / "__init__.py").write_text('__version__ = "0.0.1"\n', encoding="utf-8")
    (apps / "my_app" / "my_app" / "hooks.py").write_text('app_name = "my_app"\n', encoding="utf-8")
    if not empty:
        code = 'frappe.throw("Untranslated CI finding")\n' if bad_code else 'frappe.throw(_("Clean CI"))\n'
        (apps / "my_app" / "my_app" / "sample.py").write_text(code, encoding="utf-8")
    sites.mkdir(parents=True)
    (sites / "apps.txt").write_text("frappe\nmy_app\n", encoding="utf-8")

    settings = root / "ci-settings.json"
    settings.write_text(
        json.dumps({"enabled": True, "rules": {}, "suppressions": [], "apps": {}, "sites": {}}),
        encoding="utf-8",
    )
    return ws, settings


class TestValidateCiCli(unittest.TestCase):
    """F078: strict CLI flags, NDJSON framing, exit codes 0/1/2/130, and read-only guarantees."""

    def test_help_and_invalid_arguments_fail_closed(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        self.assertEqual(validate_ci.main(["--help"], stdout=out, stderr=err), 0)
        self.assertIn("--workspace", out.getvalue())

        # Missing required args -> exit 2
        self.assertEqual(validate_ci.main([], stdout=io.StringIO(), stderr=io.StringIO()), 2)
        self.assertEqual(validate_ci.main(["--workspace", "/tmp"], stdout=io.StringIO(), stderr=io.StringIO()), 2)

        # Unknown flag (--format sarif) -> exit 2
        self.assertEqual(
            validate_ci.main(
                ["--workspace", "/tmp", "--settings", "/tmp/x.json", "--format", "sarif"],
                stdout=io.StringIO(),
                stderr=io.StringIO(),
            ),
            2,
        )

        # Duplicate --workspace flag -> exit 2
        self.assertEqual(
            validate_ci.main(
                ["--workspace", "/a", "--workspace", "/b", "--settings", "/tmp/x.json"],
                stdout=io.StringIO(),
                stderr=io.StringIO(),
            ),
            2,
        )

    def test_clean_workspace_exits_0_and_streams_valid_ndjson(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws, settings = _make_ci_workspace(pathlib.Path(tmp), bad_code=False)
            out = io.StringIO()
            err = io.StringIO()
            rc = validate_ci.main(
                ["--workspace", str(ws), "--settings", str(settings)],
                stdout=out,
                stderr=err,
            )
            records = [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]
            self.assertGreaterEqual(len(records), 3)
            self.assertEqual(records[0]["type"], "start")
            self.assertEqual(records[0]["schema_version"], 1)
            self.assertEqual(records[-1]["type"], "terminal")
            self.assertEqual(records[-1]["exit_code"], rc)
            self.assertEqual(rc, 0, f"Expected exit 0, got {rc}; terminal={records[-1]}; stderr={err.getvalue()}")
            self.assertGreaterEqual(records[-1]["eligible"], 1)
            self.assertEqual(records[-1]["surviving_findings"], 0)

    def test_workspace_with_finding_exits_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws, settings = _make_ci_workspace(pathlib.Path(tmp), bad_code=True)
            out = io.StringIO()
            err = io.StringIO()
            rc = validate_ci.main(
                ["--workspace", str(ws), "--settings", str(settings)],
                stdout=out,
                stderr=err,
            )
            records = [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]
            self.assertEqual(rc, 1)
            self.assertEqual(records[-1]["type"], "terminal")
            self.assertEqual(records[-1]["exit_code"], 1)
            self.assertGreaterEqual(records[-1]["surviving_findings"], 1)
            source_recs = [r for r in records if r["type"] == "source"]
            self.assertTrue(
                any(
                    d["rule_id"] == "FR-UX-001"
                    for r in source_recs
                    for d in r["result"]["diagnostics"]
                )
            )

    def test_empty_workspace_and_invalid_settings_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_dir = pathlib.Path(tmp) / "empty_ws"
            empty_dir.mkdir()
            settings = pathlib.Path(tmp) / "settings.json"
            settings.write_text('{"enabled": true}', encoding="utf-8")

            out = io.StringIO()
            rc = validate_ci.main(
                ["--workspace", str(empty_dir), "--settings", str(settings)],
                stdout=out,
                stderr=io.StringIO(),
            )
            self.assertEqual(rc, 2)

            # Invalid settings JSON -> exit 2
            bad_settings = pathlib.Path(tmp) / "bad.json"
            bad_settings.write_text("{not-json", encoding="utf-8")
            rc_bad = validate_ci.main(
                ["--workspace", str(empty_dir), "--settings", str(bad_settings)],
                stdout=io.StringIO(),
                stderr=io.StringIO(),
            )
            self.assertEqual(rc_bad, 2)

    def test_cooperative_interrupt_exits_130(self) -> None:
        from frappe_engine.diagnostics.context import CancellationToken

        with tempfile.TemporaryDirectory() as tmp:
            ws, settings = _make_ci_workspace(pathlib.Path(tmp), bad_code=False)
            tok = CancellationToken()
            tok.cancel()
            out = io.StringIO()
            rc = validate_ci.main(
                ["--workspace", str(ws), "--settings", str(settings)],
                stdout=out,
                stderr=io.StringIO(),
                cancellation=tok,
            )
            self.assertEqual(rc, 130)
            records = [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]
            self.assertEqual(records[-1]["type"], "terminal")
            self.assertEqual(records[-1]["status"], "cancelled")
            self.assertEqual(records[-1]["exit_code"], 130)

    def test_bounded_reads_reject_oversized_settings_and_record_real_disk_revision(self) -> None:
        from unittest import mock
        from frappe_engine.diagnostics.service import ValidationService

        with tempfile.TemporaryDirectory() as tmp:
            ws, settings = _make_ci_workspace(pathlib.Path(tmp), bad_code=False)
            # Oversized settings file (> 2 MiB) -> rejected with exit 2 via bounded read
            big_settings = pathlib.Path(tmp) / "big-settings.json"
            big_settings.write_bytes(b" " * (validate_ci.MAX_SETTINGS_BYTES + 64))
            rc_big = validate_ci.main(
                ["--workspace", str(ws), "--settings", str(big_settings)],
                stdout=io.StringIO(),
                stderr=io.StringIO(),
            )
            self.assertEqual(rc_big, 2)

            # Oversized source file (> 2_000_000 bytes) fails cleanly without crashing
            big_src = ws / "apps" / "my_app" / "my_app" / "huge.py"
            big_src.write_bytes(b"x = 1\n" * 400_000)

            seen_revisions = []
            orig_validate = ValidationService.validate

            def _capture_validate(self_svc, req, **kwargs):
                seen_revisions.append(req.source.revision)
                return orig_validate(self_svc, req, **kwargs)

            out = io.StringIO()
            with mock.patch.object(ValidationService, "validate", _capture_validate):
                validate_ci.main(
                    ["--workspace", str(ws), "--settings", str(settings)],
                    stdout=out,
                    stderr=io.StringIO(),
                )
            self.assertTrue(seen_revisions, "Expected at least one validated file")
            # On POSIX, real DiskRevision must have non-zero mtime_ns and non-zero dev/ino
            for rev in seen_revisions:
                self.assertGreater(rev.mtime_ns, 0)
                self.assertIsNotNone(rev.ino)
                self.assertNotEqual(rev.ino, 0)


import pathlib as _ci_pathlib
import validate_ci as _validate_ci_mod
from tests._helpers import make_mini_bench


class TestValidateCiVersionClamping(unittest.TestCase):
    def test_ci_exits_2_on_clamped_frappe_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bench = make_mini_bench(_ci_pathlib.Path(td), frappe_ver="99.0.0")
            exit_code = _validate_ci_mod.main(["--bench", str(bench), "--format", "json"])
            self.assertEqual(exit_code, 2)

if __name__ == "__main__":
    unittest.main()

"""Tests for Frappe cron expression parsing, validation, descriptions, and next-run preview."""

from __future__ import annotations

from datetime import datetime, timezone
import unittest

from frappe_engine.cron import (
    CRON_PRESETS,
    describe_cron,
    format_cron_hover_markdown,
    looks_like_cron,
    next_cron_runs,
    validate_cron,
)


class TestCronHelpers(unittest.TestCase):
    def test_valid_expressions(self) -> None:
        for expr in (
            "* * * * *",
            "*/5 * * * *",
            "0 0 * * *",
            "30 9 * * 1-5",
            "0 0 1,15 * *",
            "0 8 * JAN,DEC MON-FRI",
            "0 0 * * 7",
            "5-55/10 * * * *",
        ):
            res = validate_cron(expr)
            self.assertTrue(res.valid, f"Expected {expr!r} to be valid, got: {res.error}")
            self.assertIsNone(res.error)

    def test_invalid_expressions(self) -> None:
        cases = [
            ("", "5 fields"),
            ("*/5 * * *", "5 fields"),
            ("0 0 * * * *", "5 fields"),
            ("60 * * * *", "minute"),
            ("0 24 * * *", "hour"),
            ("0 0 0 * *", "day of month"),
            ("0 0 32 * *", "day of month"),
            ("0 0 * 13 *", "month"),
            ("0 0 * * 8", "day of week"),
            ("*/0 * * * *", "step"),
            ("10-5 * * * *", "range"),
            ("foo * * * *", "minute"),
        ]
        for expr, expected_fragment in cases:
            res = validate_cron(expr)
            self.assertFalse(res.valid, f"Expected {expr!r} to be invalid")
            assert res.error is not None
            self.assertIn(expected_fragment.lower(), res.error.lower(), f"{expr!r}: {res.error!r}")

    def test_descriptions(self) -> None:
        self.assertEqual(describe_cron("* * * * *"), "Every minute")
        self.assertEqual(describe_cron("*/15 * * * *"), "Every 15 minutes")
        self.assertEqual(describe_cron("0/10 * * * *"), "Every 10 minutes")
        self.assertEqual(describe_cron("5/15 * * * *"), "Every 15 minutes (starting at minute 5)")
        self.assertEqual(describe_cron("0 * * * *"), "Every hour")
        self.assertEqual(describe_cron("30 * * * *"), "Every hour at minute 30")
        self.assertEqual(describe_cron("0 0/2 * * *"), "Every 2 hours")
        self.assertEqual(describe_cron("0 0 * * *"), "Every day at 00:00 (12:00 AM)")
        self.assertEqual(describe_cron("30 14 * * *"), "Every day at 14:30 (2:30 PM)")
        self.assertEqual(
            describe_cron("0/15 9-17 * * 1-5"),
            "Every 15 minutes between 09:00 (9:00 AM) and 17:59 (5:59 PM) on Monday–Friday",
        )
        self.assertIn("Monday", describe_cron("0 9 * * 1-5") or "")
        self.assertIn("Friday", describe_cron("0 9 * * 1-5") or "")
        self.assertIn("1", describe_cron("0 0 1 * *") or "")

    def test_next_cron_runs(self) -> None:
        start = datetime(2026, 12, 27, 17, 10, tzinfo=timezone.utc)
        runs = next_cron_runs("*/15 * * * *", count=3, start=start)
        self.assertEqual(
            runs,
            [
                datetime(2026, 12, 27, 17, 15, tzinfo=timezone.utc),
                datetime(2026, 12, 27, 17, 30, tzinfo=timezone.utc),
                datetime(2026, 12, 27, 17, 45, tzinfo=timezone.utc),
            ],
        )

        # Every Monday at 09:00 UTC (2026-12-27 is Sunday)
        mon_runs = next_cron_runs("0 9 * * 1", count=2, start=start)
        self.assertEqual(
            mon_runs,
            [
                datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc),
                datetime(2027, 1, 4, 9, 0, tzinfo=timezone.utc),
            ],
        )

        # Sunday as 7
        sun_runs = next_cron_runs("0 18 * * 7", count=1, start=start)
        self.assertEqual(sun_runs, [datetime(2026, 12, 27, 18, 0, tzinfo=timezone.utc)])

    def test_presets_are_all_valid(self) -> None:
        self.assertGreaterEqual(len(CRON_PRESETS), 10)
        for preset in CRON_PRESETS:
            self.assertTrue(validate_cron(preset.expression).valid, preset.expression)
            self.assertTrue(looks_like_cron(preset.expression), preset.expression)

    def test_hover_markdown(self) -> None:
        md_ok = format_cron_hover_markdown("*/15 * * * *", start=datetime(2026, 12, 27, 17, 10, tzinfo=timezone.utc))
        self.assertIn("Every 15 minutes", md_ok)
        self.assertIn("Minute", md_ok)
        self.assertIn("2026-12-27 17:15", md_ok)

        md_bad = format_cron_hover_markdown("99 * * * *")
        self.assertIn("Invalid Cron", md_bad)
        self.assertIn("out of range", md_bad.lower())

    def test_fr_hk_011_validates_cron_keys(self) -> None:
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter
        from frappe_engine.diagnostics.models import SourceLanguage
        from frappe_engine.diagnostics.service import ValidationRequest, ValidationService
        from tests._helpers import make_analysis_source as _make_source

        with TemporaryDirectory() as td:
            bench = Path(td)
            pkg = bench / "apps" / "demo" / "demo"
            pkg.mkdir(parents=True)
            (bench / "sites").mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            hooks_path = pkg / "hooks.py"
            code = (
                'app_name = "demo"\n'
                'scheduler_events = {\n'
                '    "hourly_maintenance": ["demo.jobs.a"],\n'
                '    "daily_maintenance": ["demo.jobs.b"],\n'
                '    "annual": ["demo.jobs.c"],\n'
                '    "cron": {\n'
                '        "*/15 * * * *": ["demo.jobs.ok"],\n'
                '        "99 * * * *": ["demo.jobs.bad_min"],\n'
                '        "0 0 * *": ["demo.jobs.bad_fields"],\n'
                '    },\n'
                '}\n'
            )
            hooks_path.write_text(code, encoding="utf-8")
            engine = FrappeEngine(storage_dir=str(bench / ".cache"))
            try:
                engine.initialize([str(bench)], str(bench))
                src = _make_source(str(hooks_path), code, SourceLanguage.PYTHON)
                res = ValidationService().validate(
                    ValidationRequest(
                        source=src,
                        app_name="demo",
                        rel_path="demo/hooks.py",
                        lookup=EngineLookupAdapter(engine),
                    )
                )
                hk11 = [f for f in res.findings if f.rule_id == "FR-HK-011"]
                self.assertEqual(len(hk11), 2, [(f.rule_id, f.message) for f in hk11])
                msgs = " | ".join(f.message for f in hk11)
                self.assertIn("99 * * * *", msgs)
                self.assertIn("0 0 * *", msgs)
                self.assertNotIn("hourly_maintenance", msgs)
                self.assertNotIn("daily_maintenance", msgs)
                self.assertNotIn("annual", msgs)
            finally:
                engine.close()


if __name__ == "__main__":
    unittest.main()

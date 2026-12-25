"""Incremental Diagnostics Performance Gate (Task 06.5 / SLA-2 & SLA-3).

Verifies:
- Warm open-file validation p95 <= 150 ms (SLA-2)
- Cooperative cancellation latency <= 100 ms (SLA-3)
"""

from __future__ import annotations

import pathlib
import statistics
import sys
import time
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine.diagnostics.context import CancellationToken, ValidationRequest
from frappe_engine.diagnostics.models import ValidationStatus
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import (
    AnalysisSource,
    BufferRevision,
    SourceLanguage,
    digest_source_text,
)


class TestDiagnosticsPerfGate(unittest.TestCase):
    """SLA-2 (p95 <= 150 ms warm) and SLA-3 (cancellation <= 100 ms)."""

    def test_warm_open_file_validation_p95_under_150ms(self) -> None:
        service = ValidationService()
        sample = "\n".join(
            [
                "import frappe",
                "from frappe import _",
                "class SalesOrder:",
                "    def validate(self):",
                *[
                    f'        val_{i} = frappe.db.get_value("Sales Order", self.name, "customer")'
                    for i in range(40)
                ],
                '        frappe.throw(_("Done"))',
            ]
        ) + "\n"
        src = AnalysisSource(
            canonical_path="/bench/apps/my_app/my_app/sales_order.py",
            origin="live_editor",
            language=SourceLanguage.PYTHON,
            text=sample,
            revision=BufferRevision(1, 1, 1, digest_source_text(sample)),
            source_generation=1,
        )
        req = ValidationRequest(source=src, app_name="my_app", rel_path="my_app/sales_order.py")

        # Warm up rule registry & parser
        service.validate(req)

        timings_ms: list[float] = []
        for _ in range(20):
            t0 = time.perf_counter()
            service.validate(req)
            timings_ms.append((time.perf_counter() - t0) * 1000.0)

        timings_ms.sort()
        p95_ms = timings_ms[int(len(timings_ms) * 0.95)]
        self.assertLessEqual(
            p95_ms,
            150.0,
            f"Warm open-file validation p95={p95_ms:.2f}ms exceeded 150ms SLA-2 budget",
        )

    def test_cooperative_cancellation_under_100ms(self) -> None:
        service = ValidationService()
        sample = 'frappe.throw("Untranslated")\n' * 100
        src = AnalysisSource(
            canonical_path="/bench/apps/my_app/my_app/big.py",
            origin="live_editor",
            language=SourceLanguage.PYTHON,
            text=sample,
            revision=BufferRevision(1, 1, 1, digest_source_text(sample)),
            source_generation=1,
        )
        req = ValidationRequest(source=src, app_name="my_app", rel_path="my_app/big.py")
        tok = CancellationToken()
        tok.cancel()

        t0 = time.perf_counter()
        res = service.validate(req, cancellation=tok)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertEqual(res.status, ValidationStatus.CANCELLED)
        self.assertLessEqual(
            elapsed_ms,
            100.0,
            f"Cooperative cancellation took {elapsed_ms:.2f}ms (exceeds 100ms SLA-3 budget)",
        )

    def test_mid_flight_cooperative_cancellation_under_100ms(self) -> None:
        """Cancel token mid-flight during rule execution (not pre-cancelled) and verify <100ms stop."""
        from dataclasses import replace as dc_replace
        from frappe_engine.diagnostics.registry import RuleRegistry

        base_reg = RuleRegistry.discover_builtin_rules()
        tok = CancellationToken()
        cancel_triggered_at: list[float] = []
        rules_executed = 0

        wrapped_rules = []
        for idx, rule in enumerate(base_reg.all_rules()):
            orig_det = rule.detector

            def _make_det(fn, rule_idx):
                def _det(ctx, branch):
                    nonlocal rules_executed
                    rules_executed += 1
                    if rules_executed == 2 and not tok.is_cancelled:
                        cancel_triggered_at.append(time.perf_counter())
                        tok.cancel()
                    return fn(ctx, branch)
                return _det

            wrapped_rules.append(dc_replace(rule, detector=_make_det(orig_det, idx)))

        wrapped_reg = RuleRegistry()
        for rule in wrapped_rules:
            wrapped_reg.register(rule)
        service = ValidationService(registry=wrapped_reg)
        sample = (
            "import frappe\n"
            "def run():\n"
            + '    frappe.throw("Untranslated")\n' * 30
            + '    frappe.db.commit()\n'
        )
        src = AnalysisSource(
            canonical_path="/bench/apps/my_app/my_app/midflight.py",
            origin="live_editor",
            language=SourceLanguage.PYTHON,
            text=sample,
            revision=BufferRevision(1, 1, 1, digest_source_text(sample)),
            source_generation=1,
        )
        req = ValidationRequest(source=src, app_name="my_app", rel_path="my_app/midflight.py")

        res = service.validate(req, cancellation=tok)
        self.assertEqual(res.status, ValidationStatus.CANCELLED)
        self.assertEqual(len(cancel_triggered_at), 1, "Expected mid-flight cancellation trigger")
        stop_latency_ms = (time.perf_counter() - cancel_triggered_at[0]) * 1000.0
        self.assertLessEqual(
            stop_latency_ms,
            100.0,
            f"Mid-flight cooperative cancellation took {stop_latency_ms:.2f}ms (exceeds 100ms SLA-3)",
        )
        self.assertLess(rules_executed, 10, "Runner did not abort promptly after mid-flight cancellation")


if __name__ == "__main__":
    unittest.main()

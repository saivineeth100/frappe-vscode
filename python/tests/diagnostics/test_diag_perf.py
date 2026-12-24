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


if __name__ == "__main__":
    unittest.main()

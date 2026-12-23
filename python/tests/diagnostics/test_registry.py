"""Unit tests for OCP RuleRegistry (Plan 03-A.2)."""

from __future__ import annotations

import pathlib
import sys
import types
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.models import (
    DiagnosticSeverity,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SourceDomain,
    SubjectKind,
)
from frappe_engine.diagnostics.registry import DuplicateRuleError, RuleRegistry


def _dummy_spec(rule_id: str, *, mandatory: bool = False) -> RuleSpec:
    return RuleSpec(
        id=rule_id,
        title=f"Rule {rule_id}",
        subject_kind=SubjectKind.CALL,
        branches=(RuleBranch(key="main", domain=SourceDomain.PYTHON, capabilities=("PYTHON",)),),
        default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
        mandatory=mandatory,
    )


class TestRuleRegistry(unittest.TestCase):
    def test_ocp_discovery_registers_system_rules_automatically(self) -> None:
        reg = RuleRegistry.discover_builtin_rules()
        ids = [r.id for r in reg.all_rules()]
        self.assertIn("FR-SYS-001", ids)
        self.assertIn("FR-SYS-002", ids)
        self.assertEqual(ids, sorted(ids))

        sys1 = reg.get("FR-SYS-001")
        sys2 = reg.get("FR-SYS-002")
        assert sys1 is not None and sys2 is not None
        self.assertTrue(sys1.mandatory)
        self.assertEqual(sys1.default_policy.severity, DiagnosticSeverity.ERROR)
        self.assertTrue(sys1.default_policy.enabled)

        self.assertFalse(sys2.mandatory)
        self.assertEqual(sys2.default_policy.severity, DiagnosticSeverity.INFO)
        self.assertFalse(sys2.default_policy.enabled)

        # FR-SYS-001 must not appear in configurable_rule_ids
        self.assertNotIn("FR-SYS-001", reg.configurable_rule_ids())
        self.assertIn("FR-SYS-002", reg.configurable_rule_ids())

    def test_duplicate_rule_id_rejected(self) -> None:
        reg = RuleRegistry()
        reg.register(_dummy_spec("FR-TST-001"))
        with self.assertRaises(DuplicateRuleError):
            reg.register(_dummy_spec("FR-TST-001"))

    def test_register_module_reads_rules_tuple(self) -> None:
        reg = RuleRegistry()
        mod = types.ModuleType("fake_category")
        mod.RULES = (_dummy_spec("FR-TST-002"), _dummy_spec("FR-TST-001"))  # type: ignore[attr-defined]
        reg.register_module(mod)
        self.assertEqual([r.id for r in reg.all_rules()], ["FR-TST-001", "FR-TST-002"])


if __name__ == "__main__":
    unittest.main()

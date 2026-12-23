"""Unit & contract tests for hierarchical diagnostic policy (Plan 03-A.1)."""

from __future__ import annotations

import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.models import DiagnosticSeverity, RuleDefaultPolicy
from frappe_engine.diagnostics.policy import (
    MAX_REPO_POLICY_BYTES,
    PolicyErrorCode,
    PolicyStatus,
    match_suppression_path,
    parse_app_policy_json,
    parse_host_settings,
    resolve_source_policy,
)

DEFAULT_CATALOG: dict[str, RuleDefaultPolicy] = {
    "FR-SYS-001": RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    "FR-SYS-002": RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    "FR-SEC-001": RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    "FR-TX-001": RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    "FR-QL-004": RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    "FR-CR-008": RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
}
CONFIGURABLE_IDS = frozenset(k for k in DEFAULT_CATALOG if k != "FR-SYS-001")


class TestSuppressionPathMatching(unittest.TestCase):
    def test_glob_patterns_match_and_reject_as_specified(self) -> None:
        self.assertTrue(match_suppression_path("patches/**/*.py", "patches/a.py"))
        self.assertTrue(match_suppression_path("patches/**/*.py", "patches/v1/a.py"))
        self.assertFalse(match_suppression_path("patches/**/*.py", "other/patches/a.py"))

        self.assertTrue(match_suppression_path("**/test_*.py", "test_a.py"))
        self.assertTrue(match_suppression_path("**/test_*.py", "module/test_a.py"))
        self.assertFalse(match_suppression_path("**/test_*.py", "module/Test_a.py"))

        self.assertTrue(match_suppression_path("legacy/**", "legacy/a.py"))
        self.assertTrue(match_suppression_path("legacy/**", "legacy/sub/b.js"))
        self.assertFalse(match_suppression_path("legacy/**", "other/legacy/a.py"))

        self.assertTrue(match_suppression_path("file?.js", "file1.js"))
        self.assertFalse(match_suppression_path("file?.js", "file12.js"))

        self.assertTrue(match_suppression_path("**", "anything/at/all.py"))
        self.assertTrue(match_suppression_path("exact.py", "exact.py"))
        self.assertFalse(match_suppression_path("exact.py", "dir/exact.py"))


class TestPolicyParsingValidation(unittest.TestCase):
    def test_valid_host_settings_and_app_policy_parse_cleanly(self) -> None:
        host_raw = {
            "enabled": True,
            "rules": {"FR-SEC-001": {"severity": "error"}},
            "suppressions": [
                {
                    "paths": ["my_app/patches/**/*.py"],
                    "rules": ["FR-TX-001"],
                    "reason": "Intentional patch transaction boundary",
                }
            ],
            "apps": {
                "frappe": {"enabled": False},
                "erpnext": {"severityMap": {"error": "warning", "warning": "info"}},
            },
            "sites": {
                "prod.localhost": {
                    "rules": {"FR-QL-004": {"enabled": False}},
                    "apps": {
                        "my_app": {
                            "rules": {"FR-QL-004": {"enabled": True, "severity": "error"}}
                        }
                    },
                }
            },
        }
        res = parse_host_settings(host_raw, configurable_rule_ids=CONFIGURABLE_IDS)
        self.assertEqual(res.status, PolicyStatus.VALID)
        self.assertIsNotNone(res.policy)
        self.assertEqual(res.issues, ())

        app_json = json.dumps(
            {
                "rules": {"FR-SEC-001": {"severity": "error"}},
                "suppressions": [
                    {
                        "paths": ["my_app/legacy/**/*.js"],
                        "rules": ["FR-CR-008"],
                        "reason": "Migration tracked by team",
                    }
                ],
            }
        )
        app_res = parse_app_policy_json(app_json, configurable_rule_ids=CONFIGURABLE_IDS)
        self.assertEqual(app_res.status, PolicyStatus.VALID)
        self.assertIsNotNone(app_res.policy)

    def test_rejects_malformed_json_bom_duplicates_and_oversized_policy(self) -> None:
        # Malformed JSON
        bad = parse_app_policy_json("{bad json", configurable_rule_ids=CONFIGURABLE_IDS)
        self.assertEqual(bad.status, PolicyStatus.INVALID)
        self.assertEqual(bad.issues[0].code, PolicyErrorCode.INVALID_JSON)

        # UTF-8 BOM rejected
        bom = parse_app_policy_json(b"\xef\xbb\xbf{}", configurable_rule_ids=CONFIGURABLE_IDS)
        self.assertEqual(bom.status, PolicyStatus.INVALID)
        self.assertEqual(bom.issues[0].code, PolicyErrorCode.INVALID_JSON)

        # Duplicate keys rejected
        dup = parse_app_policy_json(
            '{"rules": {"FR-SEC-001": {"severity": "error"}, "FR-SEC-001": {"severity": "info"}}}',
            configurable_rule_ids=CONFIGURABLE_IDS,
        )
        self.assertEqual(dup.status, PolicyStatus.INVALID)
        self.assertEqual(dup.issues[0].code, PolicyErrorCode.DUPLICATE_KEY)

        # Oversized repository policy rejected
        huge = b" " * (MAX_REPO_POLICY_BYTES + 1)
        over = parse_app_policy_json(huge, configurable_rule_ids=CONFIGURABLE_IDS)
        self.assertEqual(over.status, PolicyStatus.INVALID)
        self.assertEqual(over.issues[0].code, PolicyErrorCode.OVERSIZED)

    def test_rejects_unknown_fields_mandatory_rule_invalid_patterns_and_nested_apps(self) -> None:
        # Unknown top-level key
        res = parse_app_policy_json('{"unknownKey": true}', configurable_rule_ids=CONFIGURABLE_IDS)
        self.assertEqual(res.status, PolicyStatus.INVALID)
        self.assertEqual(res.issues[0].code, PolicyErrorCode.UNKNOWN_FIELD)

        # FR-SYS-001 is not configurable
        res = parse_app_policy_json(
            '{"rules": {"FR-SYS-001": {"enabled": false}}}',
            configurable_rule_ids=CONFIGURABLE_IDS,
        )
        self.assertEqual(res.status, PolicyStatus.INVALID)
        self.assertEqual(res.issues[0].code, PolicyErrorCode.INVALID_RULE_ID)

        # Nested apps inside repo policy is invalid
        res = parse_app_policy_json('{"apps": {"my_app": {}}}', configurable_rule_ids=CONFIGURABLE_IDS)
        self.assertEqual(res.status, PolicyStatus.INVALID)

        # Invalid suppression path patterns (absolute, traversal, embedded **, brackets)
        for bad_pat in ("/etc/passwd", "../a.py", "a/**/b/", "foo**bar.py", "a/[bc].py", "a\\b.py"):
            res = parse_app_policy_json(
                json.dumps(
                    {
                        "suppressions": [
                            {"paths": [bad_pat], "rules": ["FR-TX-001"], "reason": "test"}
                        ]
                    }
                ),
                configurable_rule_ids=CONFIGURABLE_IDS,
            )
            self.assertEqual(res.status, PolicyStatus.INVALID, msg=f"Pattern should fail: {bad_pat}")
            self.assertEqual(res.issues[0].code, PolicyErrorCode.INVALID_PATTERN)

        # Invalid app/site names
        for bad_name in ("", " my_app", "a/b", "..", "*"):
            res = parse_host_settings(
                {"apps": {bad_name: {"enabled": False}}},
                configurable_rule_ids=CONFIGURABLE_IDS,
            )
            self.assertEqual(res.status, PolicyStatus.INVALID, msg=f"App name should fail: {bad_name!r}")
            self.assertEqual(res.issues[0].code, PolicyErrorCode.INVALID_SCOPE_NAME)


class TestPolicyPrecedenceResolution(unittest.TestCase):
    def test_six_layer_precedence_severity_map_and_cumulative_suppressions(self) -> None:
        host_res = parse_host_settings(
            {
                "enabled": True,
                "rules": {"FR-SEC-001": {"severity": "error"}},
                "suppressions": [
                    {
                        "paths": ["my_app/global.py"],
                        "rules": ["FR-TX-001"],
                        "reason": "global suppression",
                    }
                ],
                "apps": {
                    "my_app": {
                        "enabled": False,
                        "severityMap": {"warning": "info"},
                        "suppressions": [
                            {
                                "paths": ["my_app/app_only.py"],
                                "rules": ["FR-CR-008"],
                                "reason": "workspace app suppression",
                            }
                        ],
                    }
                },
                "sites": {
                    "prod.localhost": {
                        "rules": {"FR-SEC-001": {"severity": "error"}},
                        "apps": {
                            "my_app": {
                                "enabled": True,
                                "severityMap": {"error": "warning", "warning": "info"},
                                "rules": {"FR-SEC-001": {"severity": "error"}},
                            }
                        },
                    }
                },
            },
            configurable_rule_ids=CONFIGURABLE_IDS,
        )
        self.assertEqual(host_res.status, PolicyStatus.VALID)
        assert host_res.policy is not None

        repo_res = parse_app_policy_json(
            json.dumps(
                {
                    "severityMap": {"error": "warning"},
                    "suppressions": [
                        {
                            "paths": ["my_app/global.py"],
                            "rules": ["FR-QL-004"],
                            "reason": "repo suppression",
                        }
                    ],
                }
            ),
            configurable_rule_ids=CONFIGURABLE_IDS,
        )
        assert repo_res.policy is not None

        # Resolve for my_app on prod.localhost at my_app/global.py
        eff = resolve_source_policy(
            DEFAULT_CATALOG,
            host_res.policy,
            app_name="my_app",
            app_repo_policy=repo_res.policy,
            site_name="prod.localhost",
            rel_path="my_app/global.py",
        )
        self.assertTrue(eff.master_enabled)
        self.assertTrue(eff.scope_enabled)  # site-app re-enabled workspace app disabled=False
        # FR-SEC-001: default(warning) -> global(error) -> repo map(warning) -> ws_app map(info)
        #   -> site(error) -> site_app map(warning) + explicit(error) => error
        self.assertEqual(eff.rules["FR-SEC-001"].severity, DiagnosticSeverity.ERROR)
        self.assertTrue(eff.rules["FR-SEC-001"].enabled)
        # Cumulative suppressions: both global (FR-TX-001) and repo (FR-QL-004) apply!
        self.assertTrue(eff.rules["FR-TX-001"].suppressed)
        self.assertTrue(eff.rules["FR-QL-004"].suppressed)
        self.assertFalse(eff.rules["FR-CR-008"].suppressed)

    def test_severity_map_does_not_chain_within_a_single_layer(self) -> None:
        host_res = parse_host_settings(
            {
                "enabled": True,
                "rules": {"FR-SEC-001": {"severity": "error"}},
                "apps": {
                    "my_app": {
                        "severityMap": {"error": "warning", "warning": "info"},
                    }
                },
            },
            configurable_rule_ids=CONFIGURABLE_IDS,
        )
        assert host_res.policy is not None
        eff = resolve_source_policy(
            DEFAULT_CATALOG,
            host_res.policy,
            app_name="my_app",
            rel_path="my_app/a.py",
        )
        # error -> warning (NOT chained to info!)
        self.assertEqual(eff.rules["FR-SEC-001"].severity, DiagnosticSeverity.WARNING)

    def test_global_master_disabled_honestly_disables_all_extension_diagnostics(self) -> None:
        host_res = parse_host_settings(
            {
                "enabled": False,
                "rules": {"FR-SEC-001": {"enabled": True}},
                "sites": {
                    "prod.localhost": {
                        "apps": {"my_app": {"enabled": True, "rules": {"FR-SEC-001": {"enabled": True}}}}
                    }
                },
            },
            configurable_rule_ids=CONFIGURABLE_IDS,
        )
        assert host_res.policy is not None
        eff = resolve_source_policy(
            DEFAULT_CATALOG,
            host_res.policy,
            app_name="my_app",
            site_name="prod.localhost",
            rel_path="my_app/a.py",
        )
        self.assertFalse(eff.master_enabled)
        for rule_id, rule_pol in eff.rules.items():
            self.assertFalse(rule_pol.enabled, msg=f"{rule_id} must be disabled when master gate is false")

    def test_reason_only_change_preserves_semantic_policy_digest(self) -> None:
        h1 = parse_host_settings(
            {
                "suppressions": [
                    {"paths": ["a.py"], "rules": ["FR-TX-001"], "reason": "Reason A"}
                ]
            },
            configurable_rule_ids=CONFIGURABLE_IDS,
        ).policy
        h2 = parse_host_settings(
            {
                "suppressions": [
                    {"paths": ["a.py"], "rules": ["FR-TX-001"], "reason": "Completely different reason B"}
                ]
            },
            configurable_rule_ids=CONFIGURABLE_IDS,
        ).policy
        assert h1 is not None and h2 is not None
        e1 = resolve_source_policy(DEFAULT_CATALOG, h1, rel_path="a.py")
        e2 = resolve_source_policy(DEFAULT_CATALOG, h2, rel_path="a.py")
        self.assertEqual(e1.policy_digest, e2.policy_digest)

    def test_pathless_snippet_marks_path_dependent_suppression_unknown(self) -> None:
        h = parse_host_settings(
            {
                "suppressions": [
                    {"paths": ["**"], "rules": ["FR-TX-001"], "reason": "all paths"}
                ]
            },
            configurable_rule_ids=CONFIGURABLE_IDS,
        ).policy
        assert h is not None
        eff = resolve_source_policy(DEFAULT_CATALOG, h, rel_path=None)
        self.assertFalse(eff.rules["FR-TX-001"].suppressed)
        self.assertTrue(eff.rules["FR-TX-001"].suppression_unknown)
        self.assertFalse(eff.rules["FR-SEC-001"].suppression_unknown)


if __name__ == "__main__":
    unittest.main()

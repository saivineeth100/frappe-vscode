"""Pure hierarchical diagnostic policy decoder, glob matcher, and resolver (component C09).

Strict boundary: zero disk I/O, zero SQLite imports, pure functions over
immutable configuration objects.
"""

from __future__ import annotations

from collections.abc import Mapping, Set as AbstractSet
from dataclasses import dataclass, field
from enum import StrEnum
import hashlib
import json
import re
from types import MappingProxyType
from typing import Any, Generic, TypeVar

from .models import DiagnosticSeverity, RuleDefaultPolicy

T = TypeVar("T")

MAX_REPO_POLICY_BYTES = 262_144  # 256 KiB (developer-docs/diagnostics/configuration.md)
MAX_HOST_POLICY_BYTES = 2_097_152  # 2 MiB
MAX_SUPPRESSIONS_PER_LAYER = 512
MAX_PATHS_PER_SUPPRESSION = 128
MAX_RULES_PER_SUPPRESSION = 85
MAX_PATTERN_LEN = 512
MAX_PATTERN_SEGMENTS = 64
MAX_REASON_LEN = 512

MANDATORY_RULE_ID = "FR-SYS-001"

_CANONICAL_RULE_RE = re.compile(r"^FR-[A-Z]+-[0-9]{3}$")
_DRIVE_PREFIX_RE = re.compile(r"^[A-Za-z]:")
_EMPTY_MAPPING: Mapping[Any, Any] = MappingProxyType({})


class PolicyLayerKind(StrEnum):
    """Ordered 6-layer diagnostic policy precedence hierarchy."""

    DEFAULT = "default"
    WORKSPACE_GLOBAL = "workspace_global"
    APP_REPOSITORY = "app_repository"
    WORKSPACE_APP = "workspace_app"
    SITE = "site"
    SITE_APP = "site_app"


class PolicyStatus(StrEnum):
    """Validity state of a decoded policy layer or effective resolution."""

    VALID = "valid"
    INVALID = "invalid"
    UNAVAILABLE = "unavailable"


class PolicyErrorCode(StrEnum):
    """Closed error codes for rejected diagnostic configuration inputs."""

    INVALID_JSON = "invalid_json"
    DUPLICATE_KEY = "duplicate_key"
    UNKNOWN_FIELD = "unknown_field"
    INVALID_TYPE = "invalid_type"
    INVALID_VALUE = "invalid_value"
    INVALID_RULE_ID = "invalid_rule_id"
    INVALID_SEVERITY = "invalid_severity"
    INVALID_SCOPE_NAME = "invalid_scope_name"
    INVALID_PATTERN = "invalid_pattern"
    INVALID_REASON = "invalid_reason"
    INVALID_NESTING = "invalid_nesting"
    OVERSIZED = "oversized"
    UNSAFE_SOURCE = "unsafe_source"
    UNREADABLE = "unreadable"


class HostSettingKey(StrEnum):
    """Allowed keys on the 5-key VS Code diagnostic configuration snapshot."""

    ENABLED = "enabled"
    RULES = "rules"
    SUPPRESSIONS = "suppressions"
    APPS = "apps"
    SITES = "sites"


class ScopePolicyKey(StrEnum):
    """Allowed keys on a scope policy (app repository, workspace app, site, site-app)."""

    ENABLED = "enabled"
    RULES = "rules"
    SEVERITY_MAP = "severityMap"
    SUPPRESSIONS = "suppressions"
    APPS = "apps"


class RuleOverrideKey(StrEnum):
    """Allowed keys on a per-rule override object."""

    ENABLED = "enabled"
    SEVERITY = "severity"


class SuppressionRecordKey(StrEnum):
    """Exact required keys on a scoped suppression record."""

    PATHS = "paths"
    RULES = "rules"
    REASON = "reason"


class ForbiddenPatternChar(StrEnum):
    """Disallowed glob metacharacters and escape characters in suppression patterns."""

    BACKSLASH = "\\"
    LBRACKET = "["
    RBRACKET = "]"
    LBRACE = "{"
    RBRACE = "}"
    BANG = "!"
    TILDE = "~"


_HOST_SETTING_KEYS = frozenset(HostSettingKey)
_SCOPE_POLICY_KEYS = frozenset(
    {
        ScopePolicyKey.ENABLED,
        ScopePolicyKey.RULES,
        ScopePolicyKey.SEVERITY_MAP,
        ScopePolicyKey.SUPPRESSIONS,
    }
)
_SITE_POLICY_KEYS = _SCOPE_POLICY_KEYS | frozenset({ScopePolicyKey.APPS})
_RULE_OVERRIDE_KEYS = frozenset(RuleOverrideKey)
_SUPPRESSION_RECORD_KEYS = frozenset(SuppressionRecordKey)
_FORBIDDEN_PATTERN_CHARS = frozenset(ForbiddenPatternChar)
_VALID_SEVERITIES: Mapping[str, DiagnosticSeverity] = MappingProxyType(
    {sev.value: sev for sev in DiagnosticSeverity}
)


@dataclass(frozen=True, slots=True)
class PolicyIssue:
    """Sanitized typed configuration issue (never leaks raw secrets or paths)."""

    code: PolicyErrorCode
    message: str
    path: str = ""


@dataclass(frozen=True, slots=True)
class RuleOverride:
    """Per-rule override within one policy layer."""

    enabled: bool | None = None
    severity: DiagnosticSeverity | None = None


@dataclass(frozen=True, slots=True)
class ScopedSuppression:
    """Single validated scoped suppression record."""

    paths: tuple[str, ...]
    rules: tuple[str, ...]
    reason: str


@dataclass(frozen=True, slots=True)
class ScopePolicy:
    """Closed scope policy used by repo policy, workspace app, site, and site-app layers."""

    enabled: bool | None = None
    rules: Mapping[str, RuleOverride] = field(default_factory=lambda: _EMPTY_MAPPING)
    severity_map: Mapping[DiagnosticSeverity, DiagnosticSeverity] = field(
        default_factory=lambda: _EMPTY_MAPPING
    )
    suppressions: tuple[ScopedSuppression, ...] = ()


@dataclass(frozen=True, slots=True)
class SitePolicy:
    """Site-level scope policy with optional per-app overrides."""

    scope: ScopePolicy = field(default_factory=ScopePolicy)
    apps: Mapping[str, ScopePolicy] = field(default_factory=lambda: _EMPTY_MAPPING)


@dataclass(frozen=True, slots=True)
class HostDiagnosticConfig:
    """Trusted VS Code host diagnostic configuration snapshot."""

    enabled: bool = True
    rules: Mapping[str, RuleOverride] = field(default_factory=lambda: _EMPTY_MAPPING)
    suppressions: tuple[ScopedSuppression, ...] = ()
    apps: Mapping[str, ScopePolicy] = field(default_factory=lambda: _EMPTY_MAPPING)
    sites: Mapping[str, SitePolicy] = field(default_factory=lambda: _EMPTY_MAPPING)


@dataclass(frozen=True, slots=True)
class PolicyParseResult(Generic[T]):
    """Outcome of strict policy decoding."""

    status: PolicyStatus
    policy: T | None
    issues: tuple[PolicyIssue, ...] = ()


@dataclass(frozen=True, slots=True)
class EffectiveRulePolicy:
    """Resolved per-rule enablement, severity, and scoped suppression state."""

    enabled: bool
    severity: DiagnosticSeverity
    suppressed: bool = False
    suppression_unknown: bool = False
    suppressed_by: tuple[ScopedSuppression, ...] = ()


@dataclass(frozen=True, slots=True)
class EffectiveSourcePolicy:
    """Complete resolved policy for one analyzed source."""

    master_enabled: bool
    scope_enabled: bool
    rules: Mapping[str, EffectiveRulePolicy]
    suppressions: tuple[ScopedSuppression, ...]
    policy_digest: str
    status: PolicyStatus = PolicyStatus.VALID
    issues: tuple[PolicyIssue, ...] = ()


# ---------------------------------------------------------------------------
# Strict JSON decoding & validation helpers
# ---------------------------------------------------------------------------


class _DuplicateKeyError(ValueError):
    def __init__(self, key: str) -> None:
        super().__init__(f"Duplicate JSON object key: {key!r}")
        self.key = key


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise _DuplicateKeyError(key)
        out[key] = value
    return out


def _reject_nonfinite_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant {token!r} is not allowed")


def _decode_strict_json(raw: str | bytes, *, max_bytes: int) -> tuple[Any | None, PolicyIssue | None]:
    if isinstance(raw, bytes):
        if len(raw) > max_bytes:
            return None, PolicyIssue(
                PolicyErrorCode.OVERSIZED,
                f"Policy payload exceeds {max_bytes} bytes limit",
            )
        if raw.startswith(b"\xef\xbb\xbf"):
            return None, PolicyIssue(
                PolicyErrorCode.INVALID_JSON,
                "Policy JSON must be UTF-8 without BOM",
            )
        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            return None, PolicyIssue(
                PolicyErrorCode.INVALID_JSON,
                "Policy JSON is not valid UTF-8",
            )
    elif isinstance(raw, str):
        if raw.startswith("\ufeff"):
            return None, PolicyIssue(
                PolicyErrorCode.INVALID_JSON,
                "Policy JSON must be UTF-8 without BOM",
            )
        if len(raw.encode("utf-8", errors="surrogatepass")) > max_bytes:
            return None, PolicyIssue(
                PolicyErrorCode.OVERSIZED,
                f"Policy payload exceeds {max_bytes} bytes limit",
            )
        text = raw
    else:
        return None, PolicyIssue(
            PolicyErrorCode.INVALID_TYPE,
            f"Expected JSON str or bytes, got {type(raw).__name__}",
        )

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_strict_object_pairs_hook,
            parse_constant=_reject_nonfinite_constant,
        )
    except _DuplicateKeyError as exc:
        return None, PolicyIssue(PolicyErrorCode.DUPLICATE_KEY, str(exc))
    except (json.JSONDecodeError, ValueError) as exc:
        return None, PolicyIssue(PolicyErrorCode.INVALID_JSON, f"Invalid policy JSON: {exc}")

    return parsed, None


def _is_valid_scope_name(name: str) -> bool:
    if not isinstance(name, str) or not name:
        return False
    if name != name.strip():
        return False
    if name in (".", ".."):
        return False
    for ch in name:
        if ord(ch) < 32 or ord(ch) == 127 or ch in ("/", "\\", "*", "?"):
            return False
    return True


def _validate_rule_id(
    rule_id: Any,
    *,
    configurable_rule_ids: AbstractSet[str] | None,
    path: str,
) -> PolicyIssue | None:
    if not isinstance(rule_id, str) or not _CANONICAL_RULE_RE.match(rule_id):
        return PolicyIssue(
            PolicyErrorCode.INVALID_RULE_ID,
            f"Invalid canonical rule ID {rule_id!r}",
            path=path,
        )
    if rule_id == MANDATORY_RULE_ID:
        return PolicyIssue(
            PolicyErrorCode.INVALID_RULE_ID,
            f"{MANDATORY_RULE_ID} is mandatory and cannot be configured or suppressed",
            path=path,
        )
    if configurable_rule_ids is not None and rule_id not in configurable_rule_ids:
        return PolicyIssue(
            PolicyErrorCode.INVALID_RULE_ID,
            f"Unknown or non-configurable rule ID {rule_id!r}",
            path=path,
        )
    return None


def validate_suppression_pattern(pattern: Any, *, path: str = "") -> PolicyIssue | None:
    """Validate a root-relative suppression glob pattern per configuration.md."""
    if not isinstance(pattern, str) or not pattern:
        return PolicyIssue(
            PolicyErrorCode.INVALID_PATTERN,
            "Suppression path pattern must be a non-empty string",
            path=path,
        )
    if len(pattern) > MAX_PATTERN_LEN:
        return PolicyIssue(
            PolicyErrorCode.INVALID_PATTERN,
            f"Suppression pattern exceeds {MAX_PATTERN_LEN} characters",
            path=path,
        )
    if pattern.startswith("/") or pattern.endswith("/"):
        return PolicyIssue(
            PolicyErrorCode.INVALID_PATTERN,
            f"Suppression pattern must be relative without leading/trailing slash: {pattern!r}",
            path=path,
        )
    if _DRIVE_PREFIX_RE.match(pattern):
        return PolicyIssue(
            PolicyErrorCode.INVALID_PATTERN,
            f"Drive-prefixed pattern is not allowed: {pattern!r}",
            path=path,
        )
    for ch in pattern:
        if ord(ch) < 32 or ord(ch) == 127 or ch in _FORBIDDEN_PATTERN_CHARS:
            return PolicyIssue(
                PolicyErrorCode.INVALID_PATTERN,
                f"Unsupported character {ch!r} in suppression pattern {pattern!r}",
                path=path,
            )
    segments = pattern.split("/")
    if len(segments) > MAX_PATTERN_SEGMENTS:
        return PolicyIssue(
            PolicyErrorCode.INVALID_PATTERN,
            f"Suppression pattern exceeds {MAX_PATTERN_SEGMENTS} segments",
            path=path,
        )
    for seg in segments:
        if not seg or seg in (".", ".."):
            return PolicyIssue(
                PolicyErrorCode.INVALID_PATTERN,
                f"Invalid path segment {seg!r} in suppression pattern {pattern!r}",
                path=path,
            )
        if "**" in seg and seg != "**":
            return PolicyIssue(
                PolicyErrorCode.INVALID_PATTERN,
                f"Embedded '**' in segment {seg!r} is not supported",
                path=path,
            )
    return None


def _parse_rules_map(
    raw: Any,
    *,
    configurable_rule_ids: AbstractSet[str] | None,
    path: str,
) -> tuple[Mapping[str, RuleOverride] | None, list[PolicyIssue]]:
    if not isinstance(raw, dict):
        return None, [PolicyIssue(PolicyErrorCode.INVALID_TYPE, "'rules' must be an object", path)]

    issues: list[PolicyIssue] = []
    parsed: dict[str, RuleOverride] = {}
    for rule_id, entry in raw.items():
        entry_path = f"{path}.{rule_id}"
        id_issue = _validate_rule_id(
            rule_id, configurable_rule_ids=configurable_rule_ids, path=entry_path
        )
        if id_issue is not None:
            issues.append(id_issue)
            continue
        if not isinstance(entry, dict):
            issues.append(
                PolicyIssue(PolicyErrorCode.INVALID_TYPE, "Rule override must be an object", entry_path)
            )
            continue
        unknown = [k for k in entry if k not in _RULE_OVERRIDE_KEYS]
        if unknown:
            issues.append(
                PolicyIssue(
                    PolicyErrorCode.UNKNOWN_FIELD,
                    f"Unknown rule override keys: {unknown}",
                    entry_path,
                )
            )
            continue
        enabled: bool | None = None
        if RuleOverrideKey.ENABLED in entry:
            raw_enabled = entry[RuleOverrideKey.ENABLED]
            if not isinstance(raw_enabled, bool):
                issues.append(
                    PolicyIssue(
                        PolicyErrorCode.INVALID_TYPE,
                        "'enabled' must be a boolean",
                        f"{entry_path}.enabled",
                    )
                )
                continue
            enabled = raw_enabled
        severity: DiagnosticSeverity | None = None
        if RuleOverrideKey.SEVERITY in entry:
            raw_sev = entry[RuleOverrideKey.SEVERITY]
            if not isinstance(raw_sev, str) or raw_sev not in _VALID_SEVERITIES:
                issues.append(
                    PolicyIssue(
                        PolicyErrorCode.INVALID_SEVERITY,
                        f"Invalid severity {raw_sev!r}; expected error|warning|info",
                        f"{entry_path}.severity",
                    )
                )
                continue
            severity = _VALID_SEVERITIES[raw_sev]
        parsed[rule_id] = RuleOverride(enabled=enabled, severity=severity)

    if issues:
        return None, issues
    return MappingProxyType(parsed), []


def _parse_severity_map(
    raw: Any, *, path: str
) -> tuple[Mapping[DiagnosticSeverity, DiagnosticSeverity] | None, list[PolicyIssue]]:
    if not isinstance(raw, dict):
        return None, [
            PolicyIssue(PolicyErrorCode.INVALID_TYPE, "'severityMap' must be an object", path)
        ]
    issues: list[PolicyIssue] = []
    parsed: dict[DiagnosticSeverity, DiagnosticSeverity] = {}
    for src_key, dst_val in raw.items():
        if not isinstance(src_key, str) or src_key not in _VALID_SEVERITIES:
            issues.append(
                PolicyIssue(
                    PolicyErrorCode.INVALID_SEVERITY,
                    f"Invalid severityMap key {src_key!r}",
                    f"{path}.{src_key}",
                )
            )
            continue
        if not isinstance(dst_val, str) or dst_val not in _VALID_SEVERITIES:
            issues.append(
                PolicyIssue(
                    PolicyErrorCode.INVALID_SEVERITY,
                    f"Invalid severityMap value {dst_val!r}",
                    f"{path}.{src_key}",
                )
            )
            continue
        parsed[_VALID_SEVERITIES[src_key]] = _VALID_SEVERITIES[dst_val]
    if issues:
        return None, issues
    return MappingProxyType(parsed), []


def _parse_suppressions(
    raw: Any,
    *,
    configurable_rule_ids: AbstractSet[str] | None,
    path: str,
) -> tuple[tuple[ScopedSuppression, ...] | None, list[PolicyIssue]]:
    if not isinstance(raw, list):
        return None, [
            PolicyIssue(PolicyErrorCode.INVALID_TYPE, "'suppressions' must be an array", path)
        ]
    if len(raw) > MAX_SUPPRESSIONS_PER_LAYER:
        return None, [
            PolicyIssue(
                PolicyErrorCode.OVERSIZED,
                f"Exceeds maximum {MAX_SUPPRESSIONS_PER_LAYER} suppression records per layer",
                path,
            )
        ]
    issues: list[PolicyIssue] = []
    records: list[ScopedSuppression] = []
    for idx, item in enumerate(raw):
        rec_path = f"{path}[{idx}]"
        if not isinstance(item, dict):
            issues.append(
                PolicyIssue(PolicyErrorCode.INVALID_TYPE, "Suppression record must be an object", rec_path)
            )
            continue
        keys = set(item.keys())
        if keys != _SUPPRESSION_RECORD_KEYS:
            missing = sorted(_SUPPRESSION_RECORD_KEYS - keys)
            extra = sorted(keys - _SUPPRESSION_RECORD_KEYS)
            code = PolicyErrorCode.UNKNOWN_FIELD if extra else PolicyErrorCode.INVALID_VALUE
            issues.append(
                PolicyIssue(
                    code,
                    f"Suppression record must have exact keys paths/rules/reason (missing={missing}, extra={extra})",
                    rec_path,
                )
            )
            continue

        raw_paths = item[SuppressionRecordKey.PATHS]
        raw_rules = item[SuppressionRecordKey.RULES]
        raw_reason = item[SuppressionRecordKey.REASON]

        if not isinstance(raw_paths, list) or not raw_paths or len(raw_paths) > MAX_PATHS_PER_SUPPRESSION:
            issues.append(
                PolicyIssue(
                    PolicyErrorCode.INVALID_PATTERN,
                    f"'paths' must be a non-empty array of at most {MAX_PATHS_PER_SUPPRESSION} patterns",
                    f"{rec_path}.paths",
                )
            )
            continue
        seen_paths: set[str] = set()
        valid_paths: list[str] = []
        path_ok = True
        for p_idx, pat in enumerate(raw_paths):
            p_issue = validate_suppression_pattern(pat, path=f"{rec_path}.paths[{p_idx}]")
            if p_issue is not None:
                issues.append(p_issue)
                path_ok = False
                break
            if pat in seen_paths:
                issues.append(
                    PolicyIssue(
                        PolicyErrorCode.INVALID_VALUE,
                        f"Duplicate path pattern {pat!r} in suppression record",
                        f"{rec_path}.paths[{p_idx}]",
                    )
                )
                path_ok = False
                break
            seen_paths.add(pat)
            valid_paths.append(pat)
        if not path_ok:
            continue

        if not isinstance(raw_rules, list) or not raw_rules or len(raw_rules) > MAX_RULES_PER_SUPPRESSION:
            issues.append(
                PolicyIssue(
                    PolicyErrorCode.INVALID_RULE_ID,
                    f"'rules' must be a non-empty array of at most {MAX_RULES_PER_SUPPRESSION} rule IDs",
                    f"{rec_path}.rules",
                )
            )
            continue
        seen_rules: set[str] = set()
        valid_rules: list[str] = []
        rules_ok = True
        for r_idx, rid in enumerate(raw_rules):
            r_issue = _validate_rule_id(
                rid, configurable_rule_ids=configurable_rule_ids, path=f"{rec_path}.rules[{r_idx}]"
            )
            if r_issue is not None:
                issues.append(r_issue)
                rules_ok = False
                break
            if rid in seen_rules:
                issues.append(
                    PolicyIssue(
                        PolicyErrorCode.INVALID_VALUE,
                        f"Duplicate rule ID {rid!r} in suppression record",
                        f"{rec_path}.rules[{r_idx}]",
                    )
                )
                rules_ok = False
                break
            seen_rules.add(rid)
            valid_rules.append(rid)
        if not rules_ok:
            continue

        if (
            not isinstance(raw_reason, str)
            or not raw_reason.strip()
            or len(raw_reason) > MAX_REASON_LEN
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in raw_reason)
        ):
            issues.append(
                PolicyIssue(
                    PolicyErrorCode.INVALID_REASON,
                    f"'reason' must be a non-blank single-line string <= {MAX_REASON_LEN} chars",
                    f"{rec_path}.reason",
                )
            )
            continue

        records.append(
            ScopedSuppression(
                paths=tuple(valid_paths),
                rules=tuple(valid_rules),
                reason=raw_reason.strip(),
            )
        )

    if issues:
        return None, issues
    return tuple(records), []


def _parse_scope_policy(
    raw: Any,
    *,
    allow_apps: bool,
    configurable_rule_ids: AbstractSet[str] | None,
    path: str,
) -> tuple[ScopePolicy | None, Mapping[str, ScopePolicy] | None, list[PolicyIssue]]:
    if not isinstance(raw, dict):
        return None, None, [
            PolicyIssue(PolicyErrorCode.INVALID_TYPE, "Scope policy must be an object", path)
        ]

    allowed = _SITE_POLICY_KEYS if allow_apps else _SCOPE_POLICY_KEYS
    unknown = [k for k in raw if k not in allowed]
    if unknown:
        code = (
            PolicyErrorCode.INVALID_NESTING
            if (not allow_apps and ScopePolicyKey.APPS in unknown)
            else PolicyErrorCode.UNKNOWN_FIELD
        )
        return None, None, [
            PolicyIssue(code, f"Disallowed scope policy keys: {unknown}", path)
        ]

    issues: list[PolicyIssue] = []
    enabled: bool | None = None
    if ScopePolicyKey.ENABLED in raw:
        raw_enabled = raw[ScopePolicyKey.ENABLED]
        if not isinstance(raw_enabled, bool):
            issues.append(
                PolicyIssue(
                    PolicyErrorCode.INVALID_TYPE, "'enabled' must be a boolean", f"{path}.enabled"
                )
            )
        else:
            enabled = raw_enabled

    rules: Mapping[str, RuleOverride] = _EMPTY_MAPPING
    if ScopePolicyKey.RULES in raw:
        parsed_rules, r_issues = _parse_rules_map(
            raw[ScopePolicyKey.RULES],
            configurable_rule_ids=configurable_rule_ids,
            path=f"{path}.rules",
        )
        issues.extend(r_issues)
        if parsed_rules is not None:
            rules = parsed_rules

    severity_map: Mapping[DiagnosticSeverity, DiagnosticSeverity] = _EMPTY_MAPPING
    if ScopePolicyKey.SEVERITY_MAP in raw:
        parsed_smap, s_issues = _parse_severity_map(
            raw[ScopePolicyKey.SEVERITY_MAP], path=f"{path}.severityMap"
        )
        issues.extend(s_issues)
        if parsed_smap is not None:
            severity_map = parsed_smap

    suppressions: tuple[ScopedSuppression, ...] = ()
    if ScopePolicyKey.SUPPRESSIONS in raw:
        parsed_sup, sup_issues = _parse_suppressions(
            raw[ScopePolicyKey.SUPPRESSIONS],
            configurable_rule_ids=configurable_rule_ids,
            path=f"{path}.suppressions",
        )
        issues.extend(sup_issues)
        if parsed_sup is not None:
            suppressions = parsed_sup

    nested_apps: dict[str, ScopePolicy] = {}
    if allow_apps and ScopePolicyKey.APPS in raw:
        raw_apps = raw[ScopePolicyKey.APPS]
        if not isinstance(raw_apps, dict):
            issues.append(
                PolicyIssue(PolicyErrorCode.INVALID_TYPE, "'apps' must be an object", f"{path}.apps")
            )
        else:
            for app_name, app_raw in raw_apps.items():
                if not _is_valid_scope_name(app_name):
                    issues.append(
                        PolicyIssue(
                            PolicyErrorCode.INVALID_SCOPE_NAME,
                            f"Invalid app name {app_name!r}",
                            f"{path}.apps.{app_name}",
                        )
                    )
                    continue
                app_scope, _, a_issues = _parse_scope_policy(
                    app_raw,
                    allow_apps=False,
                    configurable_rule_ids=configurable_rule_ids,
                    path=f"{path}.apps.{app_name}",
                )
                issues.extend(a_issues)
                if app_scope is not None:
                    nested_apps[app_name] = app_scope

    if issues:
        return None, None, issues

    return (
        ScopePolicy(
            enabled=enabled,
            rules=rules,
            severity_map=severity_map,
            suppressions=suppressions,
        ),
        MappingProxyType(nested_apps) if allow_apps else None,
        [],
    )


# ---------------------------------------------------------------------------
# Public parsers
# ---------------------------------------------------------------------------


def parse_app_policy_json(
    raw: str | bytes,
    *,
    configurable_rule_ids: AbstractSet[str] | None = None,
    max_bytes: int = MAX_REPO_POLICY_BYTES,
) -> PolicyParseResult[ScopePolicy]:
    """Strictly parse `<app-root>/frappe-diagnostics.json` content (pure, no disk I/O)."""
    decoded, decode_issue = _decode_strict_json(raw, max_bytes=max_bytes)
    if decode_issue is not None:
        return PolicyParseResult(PolicyStatus.INVALID, None, (decode_issue,))
    scope, _, issues = _parse_scope_policy(
        decoded,
        allow_apps=False,
        configurable_rule_ids=configurable_rule_ids,
        path="appPolicy",
    )
    if issues or scope is None:
        return PolicyParseResult(PolicyStatus.INVALID, None, tuple(issues))
    return PolicyParseResult(PolicyStatus.VALID, scope, ())


def parse_host_settings(
    raw: Mapping[str, Any] | str | bytes,
    *,
    configurable_rule_ids: AbstractSet[str] | None = None,
    max_bytes: int = MAX_HOST_POLICY_BYTES,
) -> PolicyParseResult[HostDiagnosticConfig]:
    """Strictly parse the 5-key VS Code host diagnostic configuration snapshot."""
    if isinstance(raw, (str, bytes)):
        decoded, decode_issue = _decode_strict_json(raw, max_bytes=max_bytes)
        if decode_issue is not None:
            return PolicyParseResult(PolicyStatus.INVALID, None, (decode_issue,))
        obj = decoded
    elif isinstance(raw, Mapping):
        obj = dict(raw)
    else:
        return PolicyParseResult(
            PolicyStatus.INVALID,
            None,
            (PolicyIssue(PolicyErrorCode.INVALID_TYPE, "Host settings must be an object"),),
        )

    if not isinstance(obj, dict):
        return PolicyParseResult(
            PolicyStatus.INVALID,
            None,
            (PolicyIssue(PolicyErrorCode.INVALID_TYPE, "Host settings must be a JSON object"),),
        )

    unknown = [k for k in obj if k not in _HOST_SETTING_KEYS]
    if unknown:
        return PolicyParseResult(
            PolicyStatus.INVALID,
            None,
            (PolicyIssue(PolicyErrorCode.UNKNOWN_FIELD, f"Unknown diagnostic setting keys: {unknown}"),),
        )

    issues: list[PolicyIssue] = []

    enabled = True
    if HostSettingKey.ENABLED in obj:
        raw_enabled = obj[HostSettingKey.ENABLED]
        if not isinstance(raw_enabled, bool):
            issues.append(
                PolicyIssue(PolicyErrorCode.INVALID_TYPE, "'enabled' must be a boolean", "enabled")
            )
        else:
            enabled = raw_enabled

    rules: Mapping[str, RuleOverride] = _EMPTY_MAPPING
    if HostSettingKey.RULES in obj:
        parsed_rules, r_issues = _parse_rules_map(
            obj[HostSettingKey.RULES],
            configurable_rule_ids=configurable_rule_ids,
            path="rules",
        )
        issues.extend(r_issues)
        if parsed_rules is not None:
            rules = parsed_rules

    suppressions: tuple[ScopedSuppression, ...] = ()
    if HostSettingKey.SUPPRESSIONS in obj:
        parsed_sup, sup_issues = _parse_suppressions(
            obj[HostSettingKey.SUPPRESSIONS],
            configurable_rule_ids=configurable_rule_ids,
            path="suppressions",
        )
        issues.extend(sup_issues)
        if parsed_sup is not None:
            suppressions = parsed_sup

    apps: dict[str, ScopePolicy] = {}
    if HostSettingKey.APPS in obj:
        raw_apps = obj[HostSettingKey.APPS]
        if not isinstance(raw_apps, dict):
            issues.append(PolicyIssue(PolicyErrorCode.INVALID_TYPE, "'apps' must be an object", "apps"))
        else:
            for app_name, app_raw in raw_apps.items():
                if not _is_valid_scope_name(app_name):
                    issues.append(
                        PolicyIssue(
                            PolicyErrorCode.INVALID_SCOPE_NAME,
                            f"Invalid app name {app_name!r}",
                            f"apps.{app_name}",
                        )
                    )
                    continue
                app_scope, _, a_issues = _parse_scope_policy(
                    app_raw,
                    allow_apps=False,
                    configurable_rule_ids=configurable_rule_ids,
                    path=f"apps.{app_name}",
                )
                issues.extend(a_issues)
                if app_scope is not None:
                    apps[app_name] = app_scope

    sites: dict[str, SitePolicy] = {}
    if HostSettingKey.SITES in obj:
        raw_sites = obj[HostSettingKey.SITES]
        if not isinstance(raw_sites, dict):
            issues.append(PolicyIssue(PolicyErrorCode.INVALID_TYPE, "'sites' must be an object", "sites"))
        else:
            for site_name, site_raw in raw_sites.items():
                if not _is_valid_scope_name(site_name):
                    issues.append(
                        PolicyIssue(
                            PolicyErrorCode.INVALID_SCOPE_NAME,
                            f"Invalid site name {site_name!r}",
                            f"sites.{site_name}",
                        )
                    )
                    continue
                site_scope, site_apps, s_issues = _parse_scope_policy(
                    site_raw,
                    allow_apps=True,
                    configurable_rule_ids=configurable_rule_ids,
                    path=f"sites.{site_name}",
                )
                issues.extend(s_issues)
                if site_scope is not None:
                    sites[site_name] = SitePolicy(
                        scope=site_scope,
                        apps=site_apps if site_apps is not None else _EMPTY_MAPPING,
                    )

    if issues:
        return PolicyParseResult(PolicyStatus.INVALID, None, tuple(issues))

    return PolicyParseResult(
        PolicyStatus.VALID,
        HostDiagnosticConfig(
            enabled=enabled,
            rules=rules,
            suppressions=suppressions,
            apps=MappingProxyType(apps),
            sites=MappingProxyType(sites),
        ),
        (),
    )


# ---------------------------------------------------------------------------
# Root-relative glob matcher
# ---------------------------------------------------------------------------


def _match_segment(pattern_seg: str, path_seg: str) -> bool:
    """Match a single path segment with ``*`` and ``?`` (no backtracking blowup)."""
    p_len = len(pattern_seg)
    s_len = len(path_seg)
    pi = 0
    si = 0
    star_p = -1
    star_s = 0
    while si < s_len:
        if pi < p_len and (pattern_seg[pi] == "?" or pattern_seg[pi] == path_seg[si]):
            pi += 1
            si += 1
        elif pi < p_len and pattern_seg[pi] == "*":
            star_p = pi
            star_s = si
            pi += 1
        elif star_p != -1:
            pi = star_p + 1
            star_s += 1
            si = star_s
        else:
            return False
    while pi < p_len and pattern_seg[pi] == "*":
        pi += 1
    return pi == p_len


def match_suppression_path(pattern: str, rel_path: str) -> bool:
    """Match a normalized root-relative POSIX path against a validated suppression glob."""
    if not pattern or not rel_path:
        return False
    norm_path = rel_path.replace("\\", "/").lstrip("/")
    p_segs = pattern.split("/")
    s_segs = norm_path.split("/")
    p_len = len(p_segs)
    s_len = len(s_segs)

    # DP over segments: memoized (pi, si)
    dp = [False] * (s_len + 1)
    dp[s_len] = True
    for pi in range(p_len - 1, -1, -1):
        new_dp = [False] * (s_len + 1)
        if p_segs[pi] == "**":
            # '**' matches 0 or more complete segments.
            suffix_any = False
            for si in range(s_len, -1, -1):
                if dp[si]:
                    suffix_any = True
                new_dp[si] = suffix_any
        else:
            for si in range(s_len - 1, -1, -1):
                if dp[si + 1] and _match_segment(p_segs[pi], s_segs[si]):
                    new_dp[si] = True
        dp = new_dp
    return dp[0]


# ---------------------------------------------------------------------------
# 6-layer precedence resolution
# ---------------------------------------------------------------------------


def _compute_policy_digest(
    master_enabled: bool,
    scope_enabled: bool,
    rules: Mapping[str, EffectiveRulePolicy],
) -> str:
    """Compute a domain-separated SHA-256 over effective semantic policy (excludes raw reasons)."""
    canonical = {
        "master_enabled": master_enabled,
        "scope_enabled": scope_enabled,
        "rules": {
            rid: {
                "enabled": pol.enabled,
                "severity": pol.severity.value,
                "suppressed": pol.suppressed,
                "suppression_unknown": pol.suppression_unknown,
            }
            for rid, pol in sorted(rules.items())
        },
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(b"frappe-policy-v1\x00" + encoded).hexdigest()


def resolve_source_policy(
    rule_defaults: Mapping[str, RuleDefaultPolicy],
    host_config: HostDiagnosticConfig | None = None,
    *,
    app_name: str | None = None,
    app_repo_policy: ScopePolicy | None = None,
    site_name: str | None = None,
    rel_path: str | None = None,
) -> EffectiveSourcePolicy:
    """Resolve effective 6-layer diagnostic policy for one source (pure, zero I/O).

    Precedence (lowest -> highest):
      1. Canonical rule defaults
      2. Workspace global (`host.rules`, `host.suppressions`)
      3. Owning app repository policy (`<app-root>/frappe-diagnostics.json`)
      4. Workspace app policy (`host.apps[app_name]`)
      5. Active site policy (`host.sites[site_name].scope`)
      6. Active site-app policy (`host.sites[site_name].apps[app_name]`)
    """
    cfg = host_config or HostDiagnosticConfig()
    master_enabled = cfg.enabled

    # Ordered layers 2..6 as ScopePolicy instances (global has no scope.enabled or severityMap).
    ordered_layers: list[ScopePolicy] = [
        ScopePolicy(enabled=None, rules=cfg.rules, suppressions=cfg.suppressions)
    ]
    if app_repo_policy is not None:
        ordered_layers.append(app_repo_policy)
    if app_name is not None and app_name in cfg.apps:
        ordered_layers.append(cfg.apps[app_name])
    if site_name is not None and site_name in cfg.sites:
        site_pol = cfg.sites[site_name]
        ordered_layers.append(site_pol.scope)
        if app_name is not None and app_name in site_pol.apps:
            ordered_layers.append(site_pol.apps[app_name])

    # Scope gate starts True; nearest explicit scope.enabled replaces it.
    scope_enabled = True
    for layer in ordered_layers[1:]:
        if layer.enabled is not None:
            scope_enabled = layer.enabled

    # Accumulate suppressions across all applicable layers.
    all_suppressions: list[ScopedSuppression] = []
    for layer in ordered_layers:
        all_suppressions.extend(layer.suppressions)

    resolved_rules: dict[str, EffectiveRulePolicy] = {}
    for rule_id, default_pol in sorted(rule_defaults.items()):
        if rule_id == MANDATORY_RULE_ID:
            # PoLA: global master gate `diagnostics.enabled: false` honestly disables all
            # extension diagnostics; otherwise FR-SYS-001 is immune to scope/rule overrides.
            resolved_rules[rule_id] = EffectiveRulePolicy(
                enabled=master_enabled,
                severity=DiagnosticSeverity.ERROR,
                suppressed=False,
                suppression_unknown=False,
            )
            continue

        rule_enabled = default_pol.enabled
        severity = default_pol.severity

        for layer in ordered_layers:
            # Apply severityMap ONCE per layer (never chains within a layer), then explicit override.
            if layer.severity_map and severity in layer.severity_map:
                severity = layer.severity_map[severity]
            override = layer.rules.get(rule_id)
            if override is not None:
                if override.enabled is not None:
                    rule_enabled = override.enabled
                if override.severity is not None:
                    severity = override.severity

        effective_enabled = bool(master_enabled and scope_enabled and rule_enabled)

        # Evaluate cumulative scoped suppressions for this rule.
        matched_sups: list[ScopedSuppression] = []
        suppression_unknown = False
        for sup in all_suppressions:
            if rule_id not in sup.rules:
                continue
            if rel_path is None:
                # Pathless snippet: path-dependent suppression cannot be proved or disproved.
                suppression_unknown = True
            elif any(match_suppression_path(pat, rel_path) for pat in sup.paths):
                matched_sups.append(sup)

        resolved_rules[rule_id] = EffectiveRulePolicy(
            enabled=effective_enabled,
            severity=severity,
            suppressed=bool(matched_sups),
            suppression_unknown=suppression_unknown and not matched_sups,
            suppressed_by=tuple(matched_sups),
        )

    rules_proxy = MappingProxyType(resolved_rules)
    digest = _compute_policy_digest(master_enabled, scope_enabled, rules_proxy)
    return EffectiveSourcePolicy(
        master_enabled=master_enabled,
        scope_enabled=scope_enabled,
        rules=rules_proxy,
        suppressions=tuple(all_suppressions),
        policy_digest=digest,
    )

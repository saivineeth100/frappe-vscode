"""Neutral, transport-free diagnostic contracts (component C29).

This module defines immutable value objects, enums, closed evidence schemas,
typed category evidence helpers, rule specifications, coverage summaries, and
validation results shared by ``ValidationService`` (``C08``), rules (``C09``),
quick-action planners (``C10``), LSP (``C11``), MCP (``C14``), and CI (``C27``).

Strict dependency boundary: imports only stdlib, ``frappe_engine.models``
(``C04``), ``frappe_engine.dependency_tracking`` (``C04``), and
``frappe_engine.spans`` (``C29``). Never imports SQLite, parsers,
rule modules, or transport libraries.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Generic, Literal, TypeVar

from ..dependency_tracking import DependencyObservation
from ..models import Digest, SourceLanguage, SourceOrigin, SourceRevision
from ..spans import SourceSpan

T = TypeVar("T")

RuleId = str
BranchKey = str


# ---------------------------------------------------------------------------
# Closed status, severity, domain, applicability, and evidence enums
# ---------------------------------------------------------------------------


class ValidationStatus(str, Enum):
    """Analysis coverage/lifecycle outcome (distinct from code correctness)."""

    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"
    REJECTED = "rejected"
    NOT_APPLICABLE = "not_applicable"
    CANCELLED = "cancelled"
    STALE = "stale"

    @property
    def is_publishable(self) -> bool:
        """Return True when findings from this status may be published to editors."""
        return self in (ValidationStatus.COMPLETE, ValidationStatus.PARTIAL)

    @property
    def is_persistable(self) -> bool:
        """Return True only when results may qualify for durable disk caching."""
        return self is ValidationStatus.COMPLETE

    @property
    def clears_prior_diagnostics(self) -> bool:
        """Return True when a current result of this status clears obsolete markers."""
        return self in (
            ValidationStatus.FAILED,
            ValidationStatus.REJECTED,
            ValidationStatus.NOT_APPLICABLE,
        )


class DiagnosticSeverity(str, Enum):
    """Canonical diagnostic severity levels."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class FactStatus(str, Enum):
    """Availability state of a request-local fact provider result."""

    COMPLETE = "complete"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"
    NOT_APPLICABLE = "not_applicable"


class SourceDomain(str, Enum):
    """Logical analysis domains used for branch selection."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    JSON = "json"
    PATCHES = "patches"
    HOOKS = "hooks"
    EMBEDDED_JS = "embedded_js"
    SUPPORTED = "supported"


class PathProfile(str, Enum):
    """Closed path applicability profiles for rule branches."""

    ALL = "all"
    NOT_TEST = "not-test"
    DOCTYPE_TREE = "doctype-tree"
    NOT_PATCH_DEMO = "not-patch-demo"
    TEST_OR_HELPER = "test-or-helper"
    HOOKS_FILE = "hooks-file"
    REPORT_PYTHON = "report-python"
    REPORT_JS = "report-js"


class SourceRole(str, Enum):
    """Closed verified source-role applicability profiles."""

    ANY = "any"
    CORE_EDIT = "core-edit"
    SCHEMA_JSON = "schema-json"
    CONTROLLER_CANDIDATE = "controller-candidate"
    PATCH_MODULE = "patch-module"
    DOCTYPE_SCRIPT = "doctype-script"
    HOOKS_FILE = "hooks-file"
    PATCHES_SOURCE = "patches-source"
    ELIGIBLE_EMBEDDED_UNIT = "eligible-embedded-unit"


class VersionProfile(str, Enum):
    """Closed framework-version applicability profiles."""

    ANY = "any"
    AVAILABILITY = "availability"
    DEPRECATION = "deprecation"
    KNOWN_HOOK_REGISTRY = "known-hook-registry"


class ProofOrigin(str, Enum):
    """Provenance of a branch match (controls edit eligibility)."""

    EXACT = "exact"
    RECOVERED_PROVEN = "recovered_proven"
    CONFIRMED_SYNTAX = "confirmed_syntax"


class FieldKind(str, Enum):
    """Closed value kinds permitted inside :class:`EvidenceField`."""

    TEXT = "text"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    SPAN = "span"
    LOCATION = "location"
    TEXTS = "texts"
    SPANS = "spans"
    LOCATIONS = "locations"


class SubjectKind(str, Enum):
    """Canonical 20-value diagnostic subject taxonomy."""

    SYNTAX_REGION = "syntax-region"
    SOURCE = "source"
    DOCTYPE_REFERENCE = "doctype-reference"
    FIELD_REFERENCE = "field-reference"
    SCHEMA_MEMBER = "schema-member"
    CALL = "call"
    API_USE = "api-use"
    CALL_TARGET = "call-target"
    FUNCTION = "function"
    HOOK_TARGET = "hook-target"
    HOOK_KEY = "hook-key"
    ARGUMENT = "argument"
    MUTATION = "mutation"
    ASSIGNMENT = "assignment"
    PATCH_ENTRY = "patch-entry"
    DICTIONARY_KEY = "dictionary-key"
    REFERENCE = "reference"
    JSON_MEMBER = "json-member"
    PARAMETER = "parameter"
    TRANSLATION = "translation"


class IssueReason(str, Enum):
    """Closed non-rule operational issue reasons reported on :class:`ValidationIssue`."""

    ACCESS_DENIED = "access_denied"
    INVALID_REQUEST = "invalid_request"
    OUT_OF_SCOPE = "out_of_scope"
    UNSUPPORTED_SOURCE = "unsupported_source"
    SOURCE_READ_FAILED = "source_read_failed"
    SOURCE_LIMIT = "source_limit"
    SOURCE_DECODE_FAILED = "source_decode_failed"
    CONTEXT_FAILED = "context_failed"
    CAPABILITY_UNAVAILABLE = "capability_unavailable"
    PROVIDER_FAILED = "provider_failed"
    RULE_FAILED = "rule_failed"
    INVALID_RULE_OUTPUT = "invalid_rule_output"
    APPLICABILITY_UNKNOWN = "applicability_unknown"
    INCOMPLETE_ANALYSIS = "incomplete_analysis"
    SUPPRESSION_UNAVAILABLE = "suppression_unavailable"
    RESOURCE_LIMIT = "resource_limit"
    CANCELLED = "cancelled"
    STALE = "stale"


class BranchState(str, Enum):
    """Per-branch execution/coverage disposition."""

    EVALUATED = "evaluated"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"
    FAILED = "failed"
    NOT_APPLICABLE = "not_applicable"
    DISABLED = "disabled"
    UNKNOWN_APPLICABILITY = "unknown_applicability"


# ---------------------------------------------------------------------------
# Fact result contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class FactIssue:
    """Non-rule issue emitted by a fact provider when coverage is partial or unavailable."""

    reason: str
    span: SourceSpan | None = None


@dataclass(frozen=True, slots=True)
class FactResult(Generic[T]):
    """Immutable request-local output of a shared fact provider."""

    status: FactStatus
    value: T | None
    issues: tuple[FactIssue, ...] = ()
    uncertain_spans: tuple[SourceSpan, ...] = ()

    def __post_init__(self) -> None:
        if self.status in (FactStatus.UNAVAILABLE, FactStatus.NOT_APPLICABLE) and self.value is not None:
            raise ValueError(f"FactResult with status {self.status.value!r} must carry value=None")


# ---------------------------------------------------------------------------
# Captured identity & source-bound location contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CapturedSourceIdentity:
    """Transport-free identity of a captured source (never embeds raw text)."""

    canonical_path: str | None
    origin: SourceOrigin
    language: SourceLanguage
    role: SourceRole
    text_digest: Digest
    revision: SourceRevision
    engine_epoch: int
    source_generation: int

    def __post_init__(self) -> None:
        if self.text_digest != self.revision.text_digest:
            raise ValueError("CapturedSourceIdentity.text_digest must match revision.text_digest")


@dataclass(frozen=True, slots=True)
class CapturedContextIdentity:
    """Serializable summary of the pinned workspace/site/policy capture."""

    engine_epoch: int
    capture_seq: int
    bench_identity: str
    scope_kind: Literal["bench", "site"]
    site_name: str | None
    registry_digest: str
    parser_digest: str
    policy_digest: str
    authorization_digest: str


@dataclass(frozen=True, slots=True)
class LocatedSpan:
    """Source span bound to its own authorized :class:`CapturedSourceIdentity`."""

    source: CapturedSourceIdentity
    span: SourceSpan


# ---------------------------------------------------------------------------
# Structured evidence, schema validation, and finding contracts
# ---------------------------------------------------------------------------

EvidenceValue = (
    str
    | int
    | bool
    | SourceSpan
    | LocatedSpan
    | tuple[str, ...]
    | tuple[SourceSpan, ...]
    | tuple[LocatedSpan, ...]
)


@dataclass(frozen=True, slots=True, order=True)
class BranchRef:
    """Canonical ``(rule_id, branch)`` identifier."""

    rule_id: RuleId
    branch: BranchKey


@dataclass(frozen=True, slots=True)
class FieldSpec:
    """Closed declaration of one typed evidence field."""

    name: str
    kind: FieldKind


def _value_matches_kind(value: object, kind: FieldKind) -> bool:
    if kind is FieldKind.TEXT:
        return isinstance(value, str)
    if kind is FieldKind.INTEGER:
        return isinstance(value, int) and not isinstance(value, bool)
    if kind is FieldKind.BOOLEAN:
        return isinstance(value, bool)
    if kind is FieldKind.SPAN:
        return isinstance(value, SourceSpan)
    if kind is FieldKind.LOCATION:
        return isinstance(value, LocatedSpan)
    if kind is FieldKind.TEXTS:
        return isinstance(value, tuple) and all(isinstance(v, str) for v in value)
    if kind is FieldKind.SPANS:
        return isinstance(value, tuple) and all(isinstance(v, SourceSpan) for v in value)
    if kind is FieldKind.LOCATIONS:
        return isinstance(value, tuple) and all(isinstance(v, LocatedSpan) for v in value)
    return False


@dataclass(frozen=True, slots=True)
class EvidenceSchema:
    """Closed required/optional typed field allowlist for a rule branch."""

    required: tuple[FieldSpec, ...] = ()
    optional: tuple[FieldSpec, ...] = ()

    def validate_fields(self, fields: tuple[EvidenceField, ...]) -> None:
        """Strictly validate *fields* against this schema, rejecting undeclared or mistyped entries."""
        required_map = {spec.name: spec.kind for spec in self.required}
        allowed_map = {**required_map, **{spec.name: spec.kind for spec in self.optional}}

        seen: set[str] = set()
        for entry in fields:
            if entry.name in seen:
                raise ValueError(f"Duplicate evidence field: {entry.name!r}")
            seen.add(entry.name)
            expected_kind = allowed_map.get(entry.name)
            if expected_kind is None:
                raise ValueError(f"Undeclared evidence field: {entry.name!r}")
            if not _value_matches_kind(entry.value, expected_kind):
                raise ValueError(
                    f"Evidence field {entry.name!r} expected {expected_kind.value}, "
                    f"got {type(entry.value).__name__}"
                )

        missing = [name for name in required_map if name not in seen]
        if missing:
            raise ValueError(f"Missing required evidence fields: {missing}")


@dataclass(frozen=True, slots=True)
class EvidenceField:
    """Single immutable named evidence value."""

    name: str
    value: EvidenceValue


@dataclass(frozen=True, slots=True)
class Evidence:
    """Structured branch-level proof backing a canonical finding."""

    branch: BranchRef
    kind: SubjectKind
    subject_span: SourceSpan
    primary_span: SourceSpan
    suppression_span: SourceSpan
    discriminator: str
    proof_origin: ProofOrigin
    fields: tuple[EvidenceField, ...]
    related: tuple[LocatedSpan, ...] = ()

    def __post_init__(self) -> None:
        names = [f.name for f in self.fields]
        if len(names) != len(set(names)):
            raise ValueError("Evidence.fields must not contain duplicate field names")
        if names != sorted(names):
            raise ValueError("Evidence.fields must be sorted by field name")


@dataclass(frozen=True, slots=True)
class FindingKey:
    """Canonical deduplication identity for a single diagnostic occurrence."""

    rule_id: RuleId
    source: CapturedSourceIdentity
    subject_span: SourceSpan
    discriminator: str = ""


@dataclass(frozen=True, slots=True)
class DiagnosticFinding:
    """Final canonical diagnostic emitted by ``ValidationService`` after policy."""

    key: FindingKey
    primary_span: SourceSpan
    severity: DiagnosticSeverity
    message: str
    evidence: tuple[Evidence, ...]
    related: tuple[LocatedSpan, ...] = ()

    def __post_init__(self) -> None:
        if not self.evidence:
            raise ValueError("DiagnosticFinding must carry at least one surviving Evidence record")
        if not self.message:
            raise ValueError("DiagnosticFinding.message must be non-empty")

    @property
    def rule_id(self) -> RuleId:
        return self.key.rule_id

    @property
    def source(self) -> CapturedSourceIdentity:
        return self.key.source

    @property
    def subject_span(self) -> SourceSpan:
        return self.key.subject_span


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """Sanitized operational or coverage issue (never a configurable rule code)."""

    reason: IssueReason
    message: str
    branch: BranchRef | None = None
    capability: str | None = None
    span: SourceSpan | None = None
    detail_code: str | None = None


@dataclass(frozen=True, slots=True)
class BranchCoverage:
    """Coverage telemetry recorded for one rule branch."""

    ref: BranchRef
    state: BranchState
    evaluated_candidates: int = 0
    indeterminate_candidates: int = 0
    raw_matches: int = 0
    surviving_matches: int | None = None
    issues: tuple[ValidationIssue, ...] = ()


@dataclass(frozen=True, slots=True)
class CoverageInfo:
    """Aggregated branch-level coverage summary for a validation run."""

    branches: tuple[BranchCoverage, ...] = ()

    @property
    def counts_by_state(self) -> dict[BranchState, int]:
        counts: dict[BranchState, int] = {}
        for branch in self.branches:
            counts[branch.state] = counts.get(branch.state, 0) + 1
        return counts


@dataclass(frozen=True, slots=True)
class DiagnosticResult:
    """Headless, transport-neutral return value of ``ValidationService.validate``."""

    status: ValidationStatus
    source: CapturedSourceIdentity | None
    context: CapturedContextIdentity | None
    findings: tuple[DiagnosticFinding, ...]
    issues: tuple[ValidationIssue, ...]
    dependencies: tuple[DependencyObservation, ...]
    coverage: CoverageInfo

    def __post_init__(self) -> None:
        if (
            self.status
            in (ValidationStatus.CANCELLED, ValidationStatus.STALE, ValidationStatus.REJECTED)
            and self.findings
        ):
            raise ValueError(
                f"DiagnosticResult with status {self.status.value!r} must not carry findings"
            )


# ---------------------------------------------------------------------------
# Rule specification contracts (OCP registration metadata)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RuleDefaultPolicy:
    """Default enablement and severity declared by a canonical rule."""

    enabled: bool
    severity: DiagnosticSeverity


@dataclass(frozen=True, slots=True)
class BranchApplicability:
    """Declarative path, source-role, and version applicability for a branch."""

    path: PathProfile = PathProfile.ALL
    role: SourceRole = SourceRole.ANY
    version: VersionProfile = VersionProfile.ANY


@dataclass(frozen=True, slots=True)
class RuleBranch:
    """Immutable declaration of one detection branch within a canonical rule."""

    key: BranchKey
    domain: SourceDomain
    capabilities: tuple[str, ...]
    upstream_selectors: tuple[str, ...] = ()
    applicability: BranchApplicability = BranchApplicability()
    evidence_schema: EvidenceSchema = EvidenceSchema()


MessageFormatter = Callable[[tuple[Evidence, ...]], str]


@dataclass(frozen=True, slots=True)
class RuleSpec:
    """Immutable metadata declaration for a canonical ``FR-*`` rule."""

    id: RuleId
    title: str
    subject_kind: SubjectKind
    branches: tuple[RuleBranch, ...]
    default_policy: RuleDefaultPolicy
    detector: Callable[..., Any] | None = None
    format_message: MessageFormatter | None = None
    mandatory: bool = False

    def __post_init__(self) -> None:
        if not self.branches:
            raise ValueError(f"RuleSpec {self.id!r} must declare at least one branch")
        if self.mandatory and self.id != "FR-SYS-001":
            raise ValueError(f"Only FR-SYS-001 may set mandatory=True, got {self.id!r}")


# ---------------------------------------------------------------------------
# Typed category evidence helpers (deterministic sorted EvidenceField builders)
# ---------------------------------------------------------------------------


def _build_sorted_fields(pairs: list[tuple[str, EvidenceValue | None]]) -> tuple[EvidenceField, ...]:
    filtered = [EvidenceField(name, value) for name, value in pairs if value is not None]
    filtered.sort(key=lambda item: item.name)
    return tuple(filtered)


@dataclass(frozen=True, slots=True)
class SyntaxEvidence:
    """Typed evidence builder for ``FR-SYS-001`` syntax findings."""

    parser: str
    error_kind: str
    expected_token: str | None = None
    error_region: SourceSpan | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("parser", self.parser),
                ("error_kind", self.error_kind),
                ("expected_token", self.expected_token),
                ("error_region", self.error_region),
            ]
        )


@dataclass(frozen=True, slots=True)
class SourceAdvisoryEvidence:
    """Typed evidence builder for ``FR-SYS-002`` framework core advisories."""

    source_role: str
    reason: str
    app: str
    module: str | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("source_role", self.source_role),
                ("reason", self.reason),
                ("app", self.app),
                ("module", self.module),
            ]
        )


@dataclass(frozen=True, slots=True)
class DocTypeEvidence:
    """Typed evidence builder for DocType reference findings (``FR-DT-*``)."""

    doctype: str
    reference_role: str
    reason: str
    app: str | None = None
    site: str | None = None
    candidates: tuple[str, ...] | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("doctype", self.doctype),
                ("reference_role", self.reference_role),
                ("reason", self.reason),
                ("app", self.app),
                ("site", self.site),
                ("candidates", self.candidates),
            ]
        )


@dataclass(frozen=True, slots=True)
class FieldEvidence:
    """Typed evidence builder for field reference findings (``FR-DT-002/007``)."""

    doctype: str
    field: str
    reference_role: str
    reason: str
    field_kind: str | None = None
    child_doctype: str | None = None
    candidates: tuple[str, ...] | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("doctype", self.doctype),
                ("field", self.field),
                ("reference_role", self.reference_role),
                ("reason", self.reason),
                ("field_kind", self.field_kind),
                ("child_doctype", self.child_doctype),
                ("candidates", self.candidates),
            ]
        )


@dataclass(frozen=True, slots=True)
class HookEvidence:
    """Typed evidence builder for hook target/key findings (``FR-HK-*``)."""

    hook: str
    target: str
    reason: str
    app: str | None = None
    target_location: LocatedSpan | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("hook", self.hook),
                ("target", self.target),
                ("reason", self.reason),
                ("app", self.app),
                ("target_location", self.target_location),
            ]
        )


@dataclass(frozen=True, slots=True)
class ApiEvidence:
    """Typed evidence builder for API/callable findings (``FR-API-*``)."""

    callee: str
    reason: str
    resolved_callee: str | None = None
    version: str | None = None
    replacement: str | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("callee", self.callee),
                ("reason", self.reason),
                ("resolved_callee", self.resolved_callee),
                ("version", self.version),
                ("replacement", self.replacement),
            ]
        )


@dataclass(frozen=True, slots=True)
class SecurityEvidence:
    """Typed evidence builder for security findings (``FR-SEC-*``)."""

    callee: str
    reason: str
    function: str | None = None
    target: str | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("callee", self.callee),
                ("reason", self.reason),
                ("function", self.function),
                ("target", self.target),
            ]
        )


@dataclass(frozen=True, slots=True)
class TransactionEvidence:
    """Typed evidence builder for transaction findings (``FR-TX-*``)."""

    callee: str
    reason: str
    function: str | None = None
    doctype: str | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("callee", self.callee),
                ("reason", self.reason),
                ("function", self.function),
                ("doctype", self.doctype),
            ]
        )


@dataclass(frozen=True, slots=True)
class PatchEvidence:
    """Typed evidence builder for patch findings (``FR-PT-*``)."""

    entry: str
    reason: str
    section: str | None = None
    module: str | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("entry", self.entry),
                ("reason", self.reason),
                ("section", self.section),
                ("module", self.module),
            ]
        )


@dataclass(frozen=True, slots=True)
class TranslationEvidence:
    """Typed evidence builder for translation findings (``FR-TR-*``)."""

    role: str
    reason: str
    key: str | None = None
    placeholders: tuple[str, ...] | None = None

    def to_fields(self) -> tuple[EvidenceField, ...]:
        return _build_sorted_fields(
            [
                ("role", self.role),
                ("reason", self.reason),
                ("key", self.key),
                ("placeholders", self.placeholders),
            ]
        )


@dataclass(frozen=True, slots=True)
class BranchOutcome:
    """Pure output returned by a rule detector for one branch."""

    evidence: tuple[Evidence, ...] = ()
    state: BranchState = BranchState.EVALUATED
    evaluated_candidates: int = 0
    indeterminate_candidates: int = 0
    issues: tuple[ValidationIssue, ...] = ()

"""Transactions & background job rules: FR-TX-001 through FR-TX-004 (WP-R04, C09)."""

from __future__ import annotations

from enum import StrEnum

from ..context import ValidationContext
from ..facts import Capability
from ..models import (
    BranchApplicability,
    BranchState,
    DiagnosticSeverity,
    FactStatus,
    PathProfile,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SourceDomain,
    SubjectKind,
)
from ..models import BranchOutcome
from ._helpers import (
    GENERIC_CALL_SCHEMA,
    GENERIC_REASON_SCHEMA,
    ParsoNodeType,
    iter_parso_calls,
    iter_parso_functions,
    make_evidence,
    parso_node_span,
    sorted_fields,
)


class LifecycleHookMethod(StrEnum):
    """Framework-owned Document lifecycle methods inside an active transaction."""

    VALIDATE = "validate"
    BEFORE_INSERT = "before_insert"
    AFTER_INSERT = "after_insert"
    BEFORE_SAVE = "before_save"
    ON_UPDATE = "on_update"
    BEFORE_SUBMIT = "before_submit"
    ON_SUBMIT = "on_submit"
    BEFORE_CANCEL = "before_cancel"
    ON_CANCEL = "on_cancel"
    ON_TRASH = "on_trash"
    AFTER_DELETE = "after_delete"
    BEFORE_UPDATE_AFTER_SUBMIT = "before_update_after_submit"
    ON_UPDATE_AFTER_SUBMIT = "on_update_after_submit"


class PostSaveMethod(StrEnum):
    """Lifecycle hooks executed AFTER the DB row has already been written."""

    ON_UPDATE = "on_update"
    AFTER_INSERT = "after_insert"
    ON_SUBMIT = "on_submit"
    ON_UPDATE_AFTER_SUBMIT = "on_update_after_submit"


class ExternalEffectCallee(StrEnum):
    """External side-effect callees that cannot be rolled back on DB failure."""

    REQUESTS_GET = "requests.get"
    REQUESTS_POST = "requests.post"
    REQUESTS_PUT = "requests.put"
    REQUESTS_DELETE = "requests.delete"
    REQUESTS_PATCH = "requests.patch"
    REQUESTS_REQUEST = "requests.request"
    FRAPPE_SENDMAIL = "frappe.sendmail"
    FRAPPE_PUBLISH_REALTIME = "frappe.publish_realtime"


_LIFECYCLE_METHODS = frozenset(LifecycleHookMethod)
_POST_SAVE_METHODS = frozenset(PostSaveMethod)
_EXTERNAL_EFFECT_CALLEES = frozenset(ExternalEffectCallee)


def _detect_manual_commit(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TX-001: Manual frappe.db.commit() inside framework-owned transaction."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee != "frappe.db.commit":
            continue
        candidates += 1
        evidence.append(
            make_evidence(
                "FR-TX-001",
                branch.key,
                SubjectKind.CALL,
                call.span,
                f"tx001:{idx}:{call.span.start}",
                sorted_fields(
                    callee=call.callee,
                    function=call.func_name,
                    reason="manual_db_commit",
                ),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_post_save_mutation(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TX-002: Post-save self.<field> = ... mutation in on_update/after_insert without db_set."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    evaluated = 0

    for fn_node, _, cls_name in iter_parso_functions(tree):
        if not cls_name:
            continue
        fn_name = getattr(getattr(fn_node, "name", None), "value", "")
        if fn_name not in _POST_SAVE_METHODS:
            continue
        evaluated += 1
        fn_code = fn_node.get_code()
        # If the method explicitly persists with db_update() or save(), skip.
        if "self.db_update(" in fn_code or "self.save(" in fn_code:
            continue

        # Walk expr_stmt nodes inside fn_node looking for `self.<attr> = ...`
        stack = list(getattr(fn_node, "children", ()))
        idx = 0
        while stack:
            node = stack.pop()
            if getattr(node, "type", None) == ParsoNodeType.EXPR_STMT:
                ch = getattr(node, "children", ())
                if len(ch) >= 3 and getattr(ch[1], "value", None) == "=":
                    lhs = ch[0]
                    if getattr(lhs, "type", None) == ParsoNodeType.ATOM_EXPR:
                        lch = getattr(lhs, "children", ())
                        if (
                            len(lch) == 2
                            and getattr(lch[0], "value", None) == "self"
                            and getattr(lch[1], "type", None) == ParsoNodeType.TRAILER
                            and len(lch[1].children) == 2
                            and getattr(lch[1].children[0], "value", None) == "."
                        ):
                            attr_name = getattr(lch[1].children[1], "value", "")
                            if attr_name and not attr_name.startswith("_") and attr_name != "flags":
                                span = parso_node_span(smap, node)
                                if span is not None:
                                    idx += 1
                                    evidence.append(
                                        make_evidence(
                                            "FR-TX-002",
                                            branch.key,
                                            SubjectKind.MUTATION,
                                            span,
                                            f"tx002:{fn_name}:{attr_name}:{span.start}",
                                            sorted_fields(
                                                field=attr_name,
                                                function=fn_name,
                                                reason="post_save_attribute_mutation",
                                            ),
                                        )
                                    )
            for c in reversed(getattr(node, "children", ())):
                stack.append(c)

    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=evaluated)


def _detect_enqueue_without_after_commit(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TX-003: frappe.enqueue() inside lifecycle hook without enqueue_after_commit=True."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee != "frappe.enqueue":
            continue
        if call.func_name not in _LIFECYCLE_METHODS:
            continue
        candidates += 1
        eac = call.kw_args.get("enqueue_after_commit")
        if eac is not None and eac.get_code().strip() == "True":
            continue
        evidence.append(
            make_evidence(
                "FR-TX-003",
                branch.key,
                SubjectKind.CALL,
                call.span,
                f"tx003:{idx}:{call.span.start}",
                sorted_fields(
                    callee=call.callee,
                    function=call.func_name,
                    reason="enqueue_without_after_commit",
                ),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_external_side_effect_in_tx(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TX-004: External HTTP/email/realtime call inside uncommitted lifecycle hook."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee not in _EXTERNAL_EFFECT_CALLEES:
            continue
        if call.func_name not in _LIFECYCLE_METHODS:
            continue
        # frappe.publish_realtime(..., after_commit=True) is safe
        if call.callee == ExternalEffectCallee.FRAPPE_PUBLISH_REALTIME:
            ac = call.kw_args.get("after_commit")
            if ac is not None and ac.get_code().strip() == "True":
                continue
        candidates += 1
        evidence.append(
            make_evidence(
                "FR-TX-004",
                branch.key,
                SubjectKind.CALL,
                call.span,
                f"tx004:{idx}:{call.callee}:{call.span.start}",
                sorted_fields(
                    callee=call.callee,
                    function=call.func_name,
                    reason="external_side_effect_in_transaction",
                ),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


FR_TX_001 = RuleSpec(
    id="FR-TX-001",
    title="Manual frappe.db.commit() inside framework-owned transaction",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            key="python-manual-commit",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            upstream_selectors=("frappe-manual-commit",),
            applicability=BranchApplicability(path=PathProfile.NOT_PATCH_DEMO),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_manual_commit,
    format_message=lambda evs: (
        "Avoid calling `frappe.db.commit()` inside framework-managed transactions; "
        "Frappe commits or rolls back automatically."
    ),
)

FR_TX_002 = RuleSpec(
    id="FR-TX-002",
    title="Post-save self.<field> mutation is not persisted",
    subject_kind=SubjectKind.MUTATION,
    branches=(
        RuleBranch(
            key="python-post-save-mutation",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            upstream_selectors=(
                "frappe-modifying-but-not-comitting",
                "frappe-modifying-but-not-comitting-other-method",
            ),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_post_save_mutation,
    format_message=lambda evs: (
        f"Assigning `self.{dict((f.name, f.value) for f in evs[0].fields).get('field')}` inside "
        f"`{dict((f.name, f.value) for f in evs[0].fields).get('function')}()` is not persisted automatically; "
        "use `self.db_set(...)` or move the assignment to `validate()`/`before_save()`."
    ),
)

FR_TX_003 = RuleSpec(
    id="FR-TX-003",
    title="Background job enqueued without enqueue_after_commit=True",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            key="python-enqueue-after-commit",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            upstream_selectors=("frappe-enqueue-without-after-commit",),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.INFO),
    detector=_detect_enqueue_without_after_commit,
    format_message=lambda evs: (
        "`frappe.enqueue()` inside a document lifecycle hook should pass `enqueue_after_commit=True` "
        "so the worker does not run before the transaction commits."
    ),
)

FR_TX_004 = RuleSpec(
    id="FR-TX-004",
    title="External side effect inside uncommitted transaction hook",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            key="python-external-side-effect",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_external_side_effect_in_tx,
    format_message=lambda evs: (
        f"External side effect `{dict((f.name, f.value) for f in evs[0].fields).get('callee')}` "
        "runs inside an uncommitted transaction hook; defer via `frappe.db.after_commit` or `after_commit=True`."
    ),
)

RULES: tuple[RuleSpec, ...] = (FR_TX_001, FR_TX_002, FR_TX_003, FR_TX_004)

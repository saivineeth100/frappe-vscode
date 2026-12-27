"""DocType & Field diagnostic rules: FR-DT-001 through FR-DT-007 (WP-R01, C09)."""

from __future__ import annotations

from enum import StrEnum

from ...registry.constants import BASE_DOC_FIELDS, CHILD_DOC_FIELDS
from ..context import ValidationContext
from ..facts import Capability
from ..facts.json import JsonArray, JsonObject, JsonString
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
    GENERIC_REASON_SCHEMA,
    line_col_span,
    line_span,
    make_evidence,
    sorted_fields,
)


class SingleReadCallee(StrEnum):
    GET_SINGLE_VALUE = "frappe.db.get_single_value"
    GET_SINGLE_DICT = "frappe.db.get_single_dict"


class RegularOnlyReadCallee(StrEnum):
    GET_ALL = "frappe.get_all"
    GET_LIST = "frappe.get_list"
    DB_GET_ALL = "frappe.db.get_all"
    DB_GET_LIST = "frappe.db.get_list"
    GET_VALUE = "frappe.get_value"
    DB_GET_VALUE = "frappe.db.get_value"


class SingleWriteCallee(StrEnum):
    SET_SINGLE_VALUE = "frappe.db.set_single_value"


class RegularOnlyWriteCallee(StrEnum):
    DB_SET_VALUE = "frappe.db.set_value"


class SubmitEventName(StrEnum):
    BEFORE_SUBMIT = "before_submit"
    ON_SUBMIT = "on_submit"
    BEFORE_CANCEL = "before_cancel"
    ON_CANCEL = "on_cancel"


_SINGLE_READ_CALLEES = frozenset(SingleReadCallee)
_REGULAR_READ_CALLEES = frozenset(RegularOnlyReadCallee)
_SINGLE_WRITE_CALLEES = frozenset(SingleWriteCallee)
_REGULAR_WRITE_CALLEES = frozenset(RegularOnlyWriteCallee)
_SUBMIT_EVENTS = frozenset(SubmitEventName)
_STANDARD_FIELDS = frozenset(BASE_DOC_FIELDS) | frozenset(CHILD_DOC_FIELDS)
class JsTableCallee(StrEnum):
    ADD_CHILD = "frm.add_child"
    CLEAR_TABLE = "frm.clear_table"


_JS_TABLE_CALLEES = frozenset(JsTableCallee)


class TableFieldType(StrEnum):
    TABLE = "Table"
    TABLE_MULTISELECT = "Table MultiSelect"


_TABLE_FIELDTYPES = frozenset(TableFieldType)


def _lookup_schema(ctx: ValidationContext, dt_name: str):
    lookup = ctx.lookup
    if lookup is None or not hasattr(lookup, "get_effective_schema"):
        return None
    return lookup.get_effective_schema(dt_name)


def _lookup_doctype(ctx: ValidationContext, dt_name: str):
    lookup = ctx.lookup
    if lookup is None or not hasattr(lookup, "get_doctype"):
        return None
    return lookup.get_doctype(dt_name)


def _find_token_span(smap, text: str, needle: str, fallback_anchor: str | None = None):
    """Locate *needle* in *text* as a precise SourceSpan, falling back to anchor or line 1."""
    if needle:
        for quote in ('"', "'"):
            quoted = f"{quote}{needle}{quote}"
            pos = text.find(quoted)
            if pos >= 0:
                return smap.span(pos, pos + len(quoted))
        pos = text.find(needle)
        if pos >= 0:
            return smap.span(pos, pos + len(needle))
    if fallback_anchor:
        pos = text.find(fallback_anchor)
        if pos >= 0:
            return smap.span(pos, pos + len(fallback_anchor))
    return line_span(smap, 1)


def _detect_unknown_doctype(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-DT-001: Unknown DocType in qualified Python/JS API or form slots."""
    if ctx.lookup is None:
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)

    evidence = []
    candidates = 0
    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = py_res.value.source_map
        builtin_tables = getattr(ctx.registry, "builtin_tables", frozenset())
        for idx, call in enumerate(py_res.value.analysis.frappe_calls):
            if not call.doctype_arg or call.doctype_is_dynamic:
                continue
            if call.doctype_arg in builtin_tables:
                continue
            candidates += 1
            res = _lookup_doctype(ctx, call.doctype_arg)
            if res is not None and res.coverage.value == "absent":
                span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
                evidence.append(
                    make_evidence(
                        "FR-DT-001",
                        branch.key,
                        SubjectKind.DOCTYPE_REFERENCE,
                        span,
                        f"dt001:py:{idx}:{call.doctype_arg}:{span.start}",
                        sorted_fields(doctype=call.doctype_arg, callee=call.callee, reason="unknown_doctype"),
                    )
                )
    elif branch.domain is SourceDomain.JAVASCRIPT:
        js_res = ctx.fact(Capability.JAVASCRIPT)
        if js_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = js_res.value.source_map
        for idx, form in enumerate(js_res.value.scan.analysis.form_handlers):
            if not form.doctype:
                continue
            candidates += 1
            res = _lookup_doctype(ctx, form.doctype)
            if res is not None and res.coverage.value == "absent":
                span = line_span(smap, form.line)
                evidence.append(
                    make_evidence(
                        "FR-DT-001",
                        branch.key,
                        SubjectKind.DOCTYPE_REFERENCE,
                        span,
                        f"dt001:js:{idx}:{form.doctype}:{span.start}",
                        sorted_fields(doctype=form.doctype, reason="unknown_doctype"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _check_call_fields(
    ctx: ValidationContext,
    branch: RuleBranch,
    smap,
    calls,
    prefix: str,
) -> tuple[list, int]:
    evidence = []
    candidates = 0
    for idx, call in enumerate(calls):
        span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
        if call.doctype_arg and not call.doctype_is_dynamic and call.field_args:
            schema_res = _lookup_schema(ctx, call.doctype_arg)
            if schema_res is not None and schema_res.value is not None:
                valid_fields = {f.fieldname for f in schema_res.value.fields} | _STANDARD_FIELDS
                for f_idx, fname in enumerate(call.field_args):
                    if not fname or fname == "*" or "." in fname or " " in fname or "(" in fname:
                        continue
                    candidates += 1
                    if fname not in valid_fields:
                        evidence.append(
                            make_evidence(
                                "FR-DT-002",
                                branch.key,
                                SubjectKind.FIELD_REFERENCE,
                                span,
                                f"dt002:{prefix}:{idx}:{f_idx}:{call.doctype_arg}.{fname}:{span.start}",
                                sorted_fields(
                                    doctype=call.doctype_arg,
                                    field=fname,
                                    callee=call.callee,
                                    reason="unknown_field",
                                ),
                            )
                        )
        # Also validate explicit filter_field_targets (target_dt, target_field)
        for ft_idx, (target_dt, target_field) in enumerate(getattr(call, "filter_field_targets", ()) or ()):
            if not target_dt or not target_field or "." in target_field or " " in target_field:
                continue
            schema_res = _lookup_schema(ctx, target_dt)
            if schema_res is None or schema_res.value is None:
                continue
            valid_fields = {f.fieldname for f in schema_res.value.fields} | _STANDARD_FIELDS
            candidates += 1
            if target_field not in valid_fields:
                evidence.append(
                    make_evidence(
                        "FR-DT-002",
                        branch.key,
                        SubjectKind.FIELD_REFERENCE,
                        span,
                        f"dt002:{prefix}:flt:{idx}:{ft_idx}:{target_dt}.{target_field}:{span.start}",
                        sorted_fields(
                            doctype=target_dt,
                            field=target_field,
                            callee=call.callee,
                            reason="unknown_filter_field",
                        ),
                    )
                )
    return evidence, candidates


def _detect_unknown_field(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-DT-002: Unknown field on a resolved DocType (Python & JS)."""
    if ctx.lookup is None:
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)

    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.status is FactStatus.NOT_APPLICABLE:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        evidence, candidates = _check_call_fields(
            ctx, branch, py_res.value.source_map, py_res.value.analysis.frappe_calls, "py"
        )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)

    if branch.domain is SourceDomain.JAVASCRIPT:
        js_res = ctx.fact(Capability.JAVASCRIPT)
        if js_res.status is FactStatus.NOT_APPLICABLE:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        if js_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        evidence, candidates = _check_call_fields(
            ctx, branch, js_res.value.source_map, js_res.value.scan.analysis.calls, "js"
        )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)

    return BranchOutcome(state=BranchState.NOT_APPLICABLE)


def _detect_invalid_field_relationship(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-DT-003: Invalid Link/Dynamic Link/Table/Table MultiSelect/fetch_from target in DocType, Custom Field, or Property Setter JSON."""
    json_res = ctx.fact(Capability.JSON)
    if json_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if json_res.value is None or not isinstance(json_res.value.root, JsonObject):
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if ctx.lookup is None:
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)

    root = json_res.value.root
    dt_node = root.get("doctype")
    if not isinstance(dt_node, JsonString):
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)

    evidence = []
    candidates = 0

    if dt_node.value == "Custom Field":
        target_dt = root.get("dt")
        fn = root.get("fieldname")
        ft = root.get("fieldtype")
        op = root.get("options")
        fn_str = fn.value if isinstance(fn, JsonString) else "custom_field"
        if isinstance(target_dt, JsonString) and target_dt.value.strip():
            candidates += 1
            res = _lookup_doctype(ctx, target_dt.value.strip())
            if res is not None and res.coverage.value == "absent":
                evidence.append(
                    make_evidence(
                        "FR-DT-003",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        target_dt.span,
                        f"dt003:cf:dt:{fn_str}:{target_dt.value}",
                        sorted_fields(field=fn_str, doctype=target_dt.value, reason="custom_field_unknown_target_doctype"),
                    )
                )
        if isinstance(ft, JsonString) and ft.value in ("Link", "Table", "Table MultiSelect") and isinstance(op, JsonString) and op.value.strip():
            candidates += 1
            res = _lookup_doctype(ctx, op.value.strip())
            if res is not None and res.coverage.value == "absent":
                evidence.append(
                    make_evidence(
                        "FR-DT-003",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        op.span,
                        f"dt003:cf:opt:{fn_str}:{op.value}",
                        sorted_fields(field=fn_str, doctype=op.value, reason="invalid_link_or_table_target"),
                    )
                )
            elif ft.value in _TABLE_FIELDTYPES and res is not None and res.value is not None and not res.value.istable:
                evidence.append(
                    make_evidence(
                        "FR-DT-003",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        op.span,
                        f"dt003:cf:not_child:{fn_str}:{op.value}",
                        sorted_fields(field=fn_str, doctype=op.value, reason="table_target_not_child_table"),
                    )
                )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)

    if dt_node.value == "Property Setter":
        target_dt = root.get("doc_type")
        field_node = root.get("field_name")
        if isinstance(target_dt, JsonString) and target_dt.value.strip():
            candidates += 1
            schema_res = _lookup_schema(ctx, target_dt.value.strip())
            if schema_res is not None and schema_res.coverage.value == "absent":
                evidence.append(
                    make_evidence(
                        "FR-DT-003",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        target_dt.span,
                        f"dt003:ps:dt:{target_dt.value}",
                        sorted_fields(field=target_dt.value, doctype=target_dt.value, reason="property_setter_unknown_doctype"),
                    )
                )
            elif (
                schema_res is not None
                and schema_res.value is not None
                and isinstance(field_node, JsonString)
                and field_node.value.strip()
            ):
                valid_fields = {f.fieldname for f in schema_res.value.fields} | _STANDARD_FIELDS
                candidates += 1
                if field_node.value.strip() not in valid_fields:
                    evidence.append(
                        make_evidence(
                            "FR-DT-003",
                            branch.key,
                            SubjectKind.SCHEMA_MEMBER,
                            field_node.span,
                            f"dt003:ps:field:{target_dt.value}:{field_node.value}",
                            sorted_fields(
                                field=field_node.value,
                                doctype=target_dt.value,
                                reason="property_setter_unknown_field",
                            ),
                        )
                    )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)

    if dt_node.value != "DocType":
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)

    fields_node = root.get("fields")
    if not isinstance(fields_node, JsonArray):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)

    local_fields: dict[str, tuple[str, str | None]] = {}
    for elem in fields_node.elements:
        if isinstance(elem, JsonObject):
            fn = elem.get("fieldname")
            ft = elem.get("fieldtype")
            op = elem.get("options")
            if isinstance(fn, JsonString) and isinstance(ft, JsonString):
                local_fields[fn.value] = (ft.value, op.value if isinstance(op, JsonString) else None)

    for idx, elem in enumerate(fields_node.elements):
        if not isinstance(elem, JsonObject):
            continue
        fn = elem.get("fieldname")
        ft = elem.get("fieldtype")
        op = elem.get("options")
        ff = elem.get("fetch_from")
        if not isinstance(fn, JsonString) or not isinstance(ft, JsonString):
            continue

        if ft.value == "Dynamic Link" and isinstance(op, JsonString) and op.value.strip():
            ref_field = op.value.strip()
            candidates += 1
            ref_info = local_fields.get(ref_field)
            if ref_info is None or ref_info[0] != "Link":
                evidence.append(
                    make_evidence(
                        "FR-DT-003",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        op.span,
                        f"dt003:dynlink:{idx}:{fn.value}:{ref_field}",
                        sorted_fields(field=fn.value, target=ref_field, reason="invalid_dynamic_link_options_field"),
                    )
                )

        if ft.value in ("Link", "Table", "Table MultiSelect") and isinstance(op, JsonString) and op.value.strip():
            target_dt_str = op.value.strip()
            candidates += 1
            res = _lookup_doctype(ctx, target_dt_str)
            if res is not None and res.coverage.value == "absent":
                evidence.append(
                    make_evidence(
                        "FR-DT-003",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        op.span,
                        f"dt003:target:{idx}:{fn.value}:{target_dt_str}",
                        sorted_fields(field=fn.value, doctype=target_dt_str, reason="invalid_link_or_table_target"),
                    )
                )
            elif (
                ft.value in _TABLE_FIELDTYPES
                and res is not None
                and res.value is not None
                and not res.value.istable
            ):
                evidence.append(
                    make_evidence(
                        "FR-DT-003",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        op.span,
                        f"dt003:not_child:{idx}:{fn.value}:{target_dt_str}",
                        sorted_fields(field=fn.value, doctype=target_dt_str, reason="table_target_not_child_table"),
                    )
                )

        if isinstance(ff, JsonString) and "." in ff.value:
            link_fn, remote_fn = ff.value.split(".", 1)
            candidates += 1
            link_info = local_fields.get(link_fn)
            if link_info is None or link_info[0] != "Link" or not link_info[1]:
                evidence.append(
                    make_evidence(
                        "FR-DT-003",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        ff.span,
                        f"dt003:fetch_link:{idx}:{fn.value}:{ff.value}",
                        sorted_fields(field=fn.value, target=ff.value, reason="invalid_fetch_from_link_field"),
                    )
                )
            else:
                target_schema = _lookup_schema(ctx, link_info[1])
                if target_schema is not None and target_schema.value is not None:
                    remote_valid = {f.fieldname for f in target_schema.value.fields} | _STANDARD_FIELDS
                    if remote_fn not in remote_valid:
                        evidence.append(
                            make_evidence(
                                "FR-DT-003",
                                branch.key,
                                SubjectKind.SCHEMA_MEMBER,
                                ff.span,
                                f"dt003:fetch_field:{idx}:{fn.value}:{ff.value}",
                                sorted_fields(
                                    field=fn.value,
                                    doctype=link_info[1],
                                    target=remote_fn,
                                    reason="invalid_fetch_from_remote_field",
                                ),
                            )
                        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_single_read_misuse(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-DT-004: Incompatible Single DocType read (read-only APIs)."""
    if ctx.lookup is None:
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(py_res.value.analysis.frappe_calls):
        if not call.doctype_arg or call.doctype_is_dynamic:
            continue
        is_single_api = call.callee in _SINGLE_READ_CALLEES
        is_regular_api = call.callee in _REGULAR_READ_CALLEES
        if not (is_single_api or is_regular_api):
            continue
        res = _lookup_doctype(ctx, call.doctype_arg)
        if res is None or res.value is None:
            continue
        candidates += 1
        if is_regular_api and res.value.issingle:
            span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
            evidence.append(
                make_evidence(
                    "FR-DT-004",
                    branch.key,
                    SubjectKind.CALL,
                    span,
                    f"dt004:single:{idx}:{call.doctype_arg}:{span.start}",
                    sorted_fields(doctype=call.doctype_arg, callee=call.callee, reason="regular_read_on_single_doctype"),
                )
            )
        elif is_single_api and not res.value.issingle:
            span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
            evidence.append(
                make_evidence(
                    "FR-DT-004",
                    branch.key,
                    SubjectKind.CALL,
                    span,
                    f"dt004:regular:{idx}:{call.doctype_arg}:{span.start}",
                    sorted_fields(doctype=call.doctype_arg, callee=call.callee, reason="single_read_on_regular_doctype"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_submit_hook_non_submittable(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-DT-005: Submit/cancel hook registered on a non-submittable DocType."""
    if ctx.lookup is None:
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    doc_events = hk_res.value.values.get("doc_events")
    if not isinstance(doc_events, dict):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)

    evidence = []
    candidates = 0
    for dt_name, ev_map in doc_events.items():
        if not isinstance(dt_name, str) or dt_name == "*" or not isinstance(ev_map, dict):
            continue
        res = _lookup_doctype(ctx, dt_name)
        if res is None or res.value is None or res.value.is_submittable:
            continue
        for ev_name in ev_map:
            if ev_name in _SUBMIT_EVENTS:
                candidates += 1
                span = _find_token_span(smap, ctx.source.text, str(ev_name), dt_name)
                evidence.append(
                    make_evidence(
                        "FR-DT-005",
                        branch.key,
                        SubjectKind.HOOK_KEY,
                        span,
                        f"dt005:{dt_name}:{ev_name}",
                        sorted_fields(doctype=dt_name, hook=ev_name, reason="submit_hook_on_non_submittable_doctype"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_single_write_misuse(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-DT-006 (PoLA fix): Incompatible Single DocType write (both directions)."""
    if ctx.lookup is None:
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(py_res.value.analysis.frappe_calls):
        if not call.doctype_arg or call.doctype_is_dynamic:
            continue
        is_single_write = call.callee in _SINGLE_WRITE_CALLEES
        is_regular_write = call.callee in _REGULAR_WRITE_CALLEES
        if not (is_single_write or is_regular_write):
            continue
        res = _lookup_doctype(ctx, call.doctype_arg)
        if res is None or res.value is None:
            continue
        candidates += 1
        if is_regular_write and res.value.issingle:
            span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
            evidence.append(
                make_evidence(
                    "FR-DT-006",
                    branch.key,
                    SubjectKind.CALL,
                    span,
                    f"dt006:single:{idx}:{call.doctype_arg}:{span.start}",
                    sorted_fields(doctype=call.doctype_arg, callee=call.callee, reason="regular_write_on_single_doctype"),
                )
            )
        elif is_single_write and not res.value.issingle:
            span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
            evidence.append(
                make_evidence(
                    "FR-DT-006",
                    branch.key,
                    SubjectKind.CALL,
                    span,
                    f"dt006:regular:{idx}:{call.doctype_arg}:{span.start}",
                    sorted_fields(doctype=call.doctype_arg, callee=call.callee, reason="single_write_on_regular_doctype"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_non_table_as_table(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-DT-007: Scalar/layout field passed to child-table role (doc.append, frm.add_child)."""
    if ctx.lookup is None:
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)

    evidence = []
    candidates = 0
    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = py_res.value.source_map
        for idx, call in enumerate(py_res.value.analysis.frappe_calls):
            if not call.doctype_arg or not call.table_field_args:
                continue
            schema_res = _lookup_schema(ctx, call.doctype_arg)
            if schema_res is None or schema_res.value is None:
                continue
            field_types = {f.fieldname: f.fieldtype for f in schema_res.value.fields}
            for t_idx, tf in enumerate(call.table_field_args):
                ft = field_types.get(tf)
                if ft is None:
                    continue
                candidates += 1
                if ft not in _TABLE_FIELDTYPES:
                    span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
                    evidence.append(
                        make_evidence(
                            "FR-DT-007",
                            branch.key,
                            SubjectKind.FIELD_REFERENCE,
                            span,
                            f"dt007:py:{idx}:{t_idx}:{call.doctype_arg}.{tf}:{span.start}",
                            sorted_fields(
                                doctype=call.doctype_arg,
                                field=tf,
                                callee=call.callee,
                                reason="non_table_field_used_as_table",
                            ),
                        )
                    )
    elif branch.domain is SourceDomain.JAVASCRIPT:
        js_res = ctx.fact(Capability.JAVASCRIPT)
        if js_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = js_res.value.source_map
        for idx, call in enumerate(js_res.value.scan.analysis.calls):
            if call.callee not in _JS_TABLE_CALLEES or not call.doctype_arg:
                continue
            table_args = call.table_field_args or (call.field_args[:1] if call.field_args else ())
            if not table_args:
                continue
            schema_res = _lookup_schema(ctx, call.doctype_arg)
            if schema_res is None or schema_res.value is None:
                continue
            field_types = {f.fieldname: f.fieldtype for f in schema_res.value.fields}
            for t_idx, tf in enumerate(table_args):
                ft = field_types.get(tf)
                if ft is None:
                    continue
                candidates += 1
                if ft not in _TABLE_FIELDTYPES:
                    span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
                    evidence.append(
                        make_evidence(
                            "FR-DT-007",
                            branch.key,
                            SubjectKind.FIELD_REFERENCE,
                            span,
                            f"dt007:js:{idx}:{t_idx}:{call.doctype_arg}.{tf}:{span.start}",
                            sorted_fields(
                                doctype=call.doctype_arg,
                                field=tf,
                                callee=call.callee,
                                reason="non_table_field_used_as_table",
                            ),
                        )
                    )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


FR_DT_001 = RuleSpec(
    id="FR-DT-001",
    title="Unknown DocType",
    subject_kind=SubjectKind.DOCTYPE_REFERENCE,
    branches=(
        RuleBranch(
            "python-doctype",
            SourceDomain.PYTHON,
            ("PYTHON",),
            applicability=BranchApplicability(path=PathProfile.NOT_TEST),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
        RuleBranch(
            "js-doctype",
            SourceDomain.JAVASCRIPT,
            ("JAVASCRIPT",),
            applicability=BranchApplicability(path=PathProfile.NOT_TEST),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_unknown_doctype,
    format_message=lambda evs: f"Unknown DocType '{dict((f.name, f.value) for f in evs[0].fields).get('doctype')}'.",
)

FR_DT_002 = RuleSpec(
    id="FR-DT-002",
    title="Unknown field",
    subject_kind=SubjectKind.FIELD_REFERENCE,
    branches=(
        RuleBranch(
            "python-field",
            SourceDomain.PYTHON,
            ("PYTHON",),
            applicability=BranchApplicability(path=PathProfile.NOT_TEST),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
        RuleBranch(
            "js-field",
            SourceDomain.JAVASCRIPT,
            ("JAVASCRIPT",),
            applicability=BranchApplicability(path=PathProfile.NOT_TEST),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_unknown_field,
    format_message=lambda evs: (
        f"Unknown field '{dict((f.name, f.value) for f in evs[0].fields).get('field')}' "
        f"on DocType '{dict((f.name, f.value) for f in evs[0].fields).get('doctype')}'."
    ),
)

FR_DT_003 = RuleSpec(
    id="FR-DT-003",
    title="Invalid field relationship",
    subject_kind=SubjectKind.SCHEMA_MEMBER,
    branches=(RuleBranch("json-schema-relations", SourceDomain.JSON, ("JSON",), evidence_schema=GENERIC_REASON_SCHEMA),),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_invalid_field_relationship,
    format_message=lambda evs: (
        f"Invalid field relationship on '{dict((f.name, f.value) for f in evs[0].fields).get('field')}': "
        f"{dict((f.name, f.value) for f in evs[0].fields).get('reason')}."
    ),
)

FR_DT_004 = RuleSpec(
    id="FR-DT-004",
    title="Incompatible Single DocType read",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            "python-single-read",
            SourceDomain.PYTHON,
            ("PYTHON",),
            upstream_selectors=("frappe-single-value-type-safety",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_single_read_misuse,
    format_message=lambda evs: (
        f"Incompatible Single DocType read `{dict((f.name, f.value) for f in evs[0].fields).get('callee')}` "
        f"for DocType '{dict((f.name, f.value) for f in evs[0].fields).get('doctype')}'."
    ),
)

FR_DT_005 = RuleSpec(
    id="FR-DT-005",
    title="Submit hook on a non-submittable DocType",
    subject_kind=SubjectKind.HOOK_KEY,
    branches=(RuleBranch("hooks-submit-event", SourceDomain.HOOKS, ("HOOKS",), evidence_schema=GENERIC_REASON_SCHEMA),),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_submit_hook_non_submittable,
    format_message=lambda evs: (
        f"Submit/cancel hook '{dict((f.name, f.value) for f in evs[0].fields).get('hook')}' "
        f"registered on non-submittable DocType '{dict((f.name, f.value) for f in evs[0].fields).get('doctype')}'."
    ),
)

FR_DT_006 = RuleSpec(
    id="FR-DT-006",
    title="Incompatible Single DocType write",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            "python-single-write",
            SourceDomain.PYTHON,
            ("PYTHON",),
            upstream_selectors=("frappe-set-value-semantics",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_single_write_misuse,
    format_message=lambda evs: (
        f"Incompatible Single DocType write `{dict((f.name, f.value) for f in evs[0].fields).get('callee')}` "
        f"for DocType '{dict((f.name, f.value) for f in evs[0].fields).get('doctype')}'."
    ),
)

FR_DT_007 = RuleSpec(
    id="FR-DT-007",
    title="Non-table field used as table",
    subject_kind=SubjectKind.FIELD_REFERENCE,
    branches=(
        RuleBranch("python-table-field", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_REASON_SCHEMA),
        RuleBranch("js-table-field", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), evidence_schema=GENERIC_REASON_SCHEMA),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_non_table_as_table,
    format_message=lambda evs: (
        f"Field '{dict((f.name, f.value) for f in evs[0].fields).get('field')}' on DocType "
        f"'{dict((f.name, f.value) for f in evs[0].fields).get('doctype')}' is not a Table field."
    ),
)

RULES: tuple[RuleSpec, ...] = (
    FR_DT_001,
    FR_DT_002,
    FR_DT_003,
    FR_DT_004,
    FR_DT_005,
    FR_DT_006,
    FR_DT_007,
)

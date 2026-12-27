"""Transactions & Security quick-action providers (10 actions, all needsConfirmation=True, C10)."""

from __future__ import annotations

import re

from ...spans import SourceSpan
from .edits import ActionPlan, ActionRisk, make_single_file_edit_plan
from .registry import FixContext, FixProviderSpec


def _plan_remove_manual_commit(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    line_start = ctx.source.text.rfind("\n", 0, span.start) + 1
    line_end = ctx.source.text.find("\n", span.end)
    line_end = len(ctx.source.text) if line_end == -1 else line_end + 1
    return make_single_file_edit_plan(
        action_id="frappe.fix.remove-manual-commit",
        title="Remove manual frappe.db.commit()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(line_start, line_end),
        new_text="",
        needs_confirmation=True,
    )


def _plan_enqueue_after_commit(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    if not snippet.endswith(")"):
        return None
    insert_pos = span.end - 1
    prefix = "" if snippet[:-1].rstrip().endswith("(") else ", "
    return make_single_file_edit_plan(
        action_id="frappe.fix.enqueue-after-commit",
        title="Add enqueue_after_commit=True to frappe.enqueue()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(insert_pos, insert_pos),
        new_text=f"{prefix}enqueue_after_commit=True",
        needs_confirmation=True,
    )


def _plan_parameterize_sql(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.parameterize-sql (FR-SEC-001, F057): rewrite simple f-string SQL to %s params."""
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    m = re.search(r"f(['\"])(.*?)\1", snippet)
    if not m:
        return None
    exprs: list[str] = []

    def _repl(match: re.Match[str]) -> str:
        exprs.append(match.group(1).strip())
        return "%s"

    q = m.group(1)
    template = re.sub(r"\{([^{}]+)\}", _repl, m.group(2))
    if not exprs:
        return None
    params_tuple = f"({', '.join(exprs)},)" if len(exprs) == 1 else f"({', '.join(exprs)})"
    new_snippet = snippet[: m.start()] + f"{q}{template}{q}, {params_tuple}" + snippet[m.end() :]
    return make_single_file_edit_plan(
        action_id="frappe.fix.parameterize-sql",
        title="Parameterize frappe.db.sql() query",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_snippet,
        needs_confirmation=True,
    )


def _plan_add_rate_limiter(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    line_start = ctx.source.text.rfind("\n", 0, span.start) + 1
    return make_single_file_edit_plan(
        action_id="frappe.fix.add-rate-limiter",
        title="Add @rate_limit() decorator to guest endpoint",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(line_start, line_start),
        new_text="@frappe.rate_limiter.rate_limit(limit=20, seconds=60)\n",
        needs_confirmation=True,
    )


def _plan_enforce_permission_throw(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    if not snippet.endswith(")"):
        return None
    insert_pos = span.end - 1
    prefix = "" if snippet[:-1].rstrip().endswith("(") else ", "
    return make_single_file_edit_plan(
        action_id="frappe.fix.enforce-permission-throw",
        title="Add throw=True to frappe.has_permission()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(insert_pos, insert_pos),
        new_text=f"{prefix}throw=True",
        needs_confirmation=True,
    )


def _plan_scope_realtime_event(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    if not snippet.endswith(")"):
        return None
    insert_pos = span.end - 1
    prefix = "" if snippet[:-1].rstrip().endswith("(") else ", "
    return make_single_file_edit_plan(
        action_id="frappe.fix.scope-realtime-event",
        title="Scope frappe.publish_realtime() to user=frappe.session.user",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(insert_pos, insert_pos),
        new_text=f"{prefix}user=frappe.session.user",
        needs_confirmation=True,
    )


def _find_matching_python_paren(text: str, open_idx: int, limit: int | None = None) -> int:
    """Find matching ')' for '(' at open_idx, ignoring Python strings and '#' comments."""
    end = len(text) if limit is None else min(len(text), limit)
    if open_idx < 0 or open_idx >= end or text[open_idx] != "(":
        return -1
    depth = 0
    i = open_idx
    quote: str | None = None
    while i < end:
        ch = text[i]
        if quote is not None:
            if ch == "\\":
                i += 2
                continue
            if text.startswith(quote, i):
                i += len(quote)
                quote = None
                continue
            i += 1
            continue
        if ch == "#":
            nl = text.find("\n", i, end)
            if nl == -1:
                return -1
            i = nl + 1
            continue
        if ch in ("'", '"'):
            if text[i : i + 3] in ("'''", '"""'):
                quote = text[i : i + 3]
                i += 3
            else:
                quote = ch
                i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _strip_python_comment_and_strings(line: str) -> str:
    """Return code characters outside strings/comments for rough line-level paren balancing."""
    out: list[str] = []
    i = 0
    quote: str | None = None
    while i < len(line):
        ch = line[i]
        if quote is not None:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch == "#":
            break
        if ch in ("'", '"'):
            quote = ch
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _find_enclosing_whitelist_line(text: str, smap: Any, start_offset: int) -> int | None:
    """Walk backwards strictly through the target function's own decorator stack for @frappe.whitelist."""
    fn_line_0, _ = smap.to_position(start_offset)
    line_idx = fn_line_0 - 1
    paren_depth = 0
    while line_idx >= 0:
        line_start = smap.from_position(line_idx, 0)
        line_end = (
            smap.from_position(line_idx + 1, 0)
            if line_idx + 1 < smap.line_count
            else len(text)
        )
        raw_line = text[line_start:line_end].rstrip("\r\n")
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            line_idx -= 1
            continue
        code_only = _strip_python_comment_and_strings(stripped)
        paren_depth += code_only.count(")") - code_only.count("(")
        if stripped.startswith("@"):
            if re.match(r"^@frappe\.whitelist(?:\s|\(|$)", stripped):
                return line_idx
            line_idx -= 1
            continue
        if paren_depth > 0:
            line_idx -= 1
            continue
        # Reached non-decorator code (e.g. an earlier function body): stop immediately.
        break
    return None


def _plan_use_test_whitelist(ctx: FixContext) -> ActionPlan | None:
    text = ctx.source.text
    smap = ctx.source_map
    whitelist_line_0 = _find_enclosing_whitelist_line(text, smap, ctx.finding.primary_span.start)
    if whitelist_line_0 is None:
        return None
    dec_start = smap.from_position(whitelist_line_0, 0)
    first_line_end = (
        smap.from_position(whitelist_line_0 + 1, 0)
        if whitelist_line_0 + 1 < smap.line_count
        else len(text)
    )
    marker_pos = text.find("@frappe.whitelist", dec_start, first_line_end)
    delete_end = first_line_end
    if marker_pos != -1:
        idx = marker_pos + len("@frappe.whitelist")
        while idx < first_line_end and text[idx] in " \t":
            idx += 1
        if idx < first_line_end and text[idx] == "(":
            close_idx = _find_matching_python_paren(text, idx, ctx.finding.primary_span.start)
            if close_idx != -1:
                end_line_0, _ = smap.to_position(close_idx)
                delete_end = (
                    smap.from_position(end_line_0 + 1, 0)
                    if end_line_0 + 1 < smap.line_count
                    else len(text)
                )
    return make_single_file_edit_plan(
        action_id="frappe.fix.use-test-whitelist",
        title="Remove @frappe.whitelist() from test function",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=smap,
        span=SourceSpan(dec_start, delete_end),
        new_text="",
        needs_confirmation=True,
    )


def _plan_stringify_exception(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    text = ctx.source.text
    line_start = text.rfind("\n", 0, span.start) + 1
    before_on_line = text[line_start : span.start].strip()
    if before_on_line == "":
        new_text = "frappe.log_error(title='Error')"
    else:
        # Expression context (e.g., return / frappe.throw / assignment): keep string type safe
        new_text = "frappe._('An unexpected error occurred. Please check Error Log.')"
    return make_single_file_edit_plan(
        action_id="frappe.fix.stringify-exception",
        title="Avoid returning raw traceback to clients",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=True,
    )


def _plan_annotate_endpoint_parameter(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    param_text = ctx.source.text[span.start : span.end]
    ann = ctx.candidate_choice or "str"
    if ":" in param_text:
        return None
    if "=" in param_text:
        name_part, default_part = param_text.split("=", 1)
        new_text = f"{name_part.strip()}: {ann} = {default_part.strip()}"
    else:
        new_text = f"{param_text.strip()}: {ann}"
    return make_single_file_edit_plan(
        action_id="frappe.fix.annotate-endpoint-parameter",
        title=f"Annotate endpoint parameter with `{ann}`",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=True,
    )


def _plan_restrict_http_methods(ctx: FixContext) -> ActionPlan | None:
    text = ctx.source.text
    smap = ctx.source_map
    whitelist_line_0 = _find_enclosing_whitelist_line(text, smap, ctx.finding.primary_span.start)
    if whitelist_line_0 is None:
        return None

    dec_start = smap.from_position(whitelist_line_0, 0)
    dec_end = (
        smap.from_position(whitelist_line_0 + 1, 0)
        if whitelist_line_0 + 1 < smap.line_count
        else len(text)
    )
    dec_line = text[dec_start:dec_end]
    marker_pos = dec_line.find("@frappe.whitelist")
    if marker_pos == -1:
        return None
    abs_marker = dec_start + marker_pos
    after_marker = abs_marker + len("@frappe.whitelist")
    paren_pos = after_marker
    while paren_pos < dec_end and text[paren_pos] in " \t":
        paren_pos += 1

    if paren_pos < len(text) and text[paren_pos] == "(":
        close_idx = _find_matching_python_paren(text, paren_pos, ctx.finding.primary_span.start)
        if close_idx == -1:
            return None
        inside = text[paren_pos + 1 : close_idx].strip()
        prefix = ", " if inside else ""
        insert_span = SourceSpan(close_idx, close_idx)
        new_text = f"{prefix}methods=['POST']"
    else:
        # Bare @frappe.whitelist without parentheses
        insert_span = SourceSpan(after_marker, after_marker)
        new_text = "(methods=['POST'])"

    return make_single_file_edit_plan(
        action_id="frappe.fix.restrict-http-methods",
        title="Restrict @frappe.whitelist() to methods=['POST']",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=smap,
        span=insert_span,
        new_text=new_text,
        needs_confirmation=True,
    )


PROVIDERS: tuple[FixProviderSpec, ...] = (
    FixProviderSpec("frappe.fix.remove-manual-commit", "Remove manual frappe.db.commit()", ActionRisk.REVIEWED_EDIT, ("FR-TX-001",), planner=_plan_remove_manual_commit),
    FixProviderSpec("frappe.fix.enqueue-after-commit", "Add enqueue_after_commit=True", ActionRisk.REVIEWED_EDIT, ("FR-TX-003",), planner=_plan_enqueue_after_commit),
    FixProviderSpec("frappe.fix.parameterize-sql", "Parameterize SQL query", ActionRisk.REVIEWED_EDIT, ("FR-SEC-001",), planner=_plan_parameterize_sql),
    FixProviderSpec("frappe.fix.add-rate-limiter", "Add rate limiter to guest endpoint", ActionRisk.REVIEWED_EDIT, ("FR-SEC-002",), planner=_plan_add_rate_limiter),
    FixProviderSpec("frappe.fix.enforce-permission-throw", "Add throw=True to has_permission()", ActionRisk.REVIEWED_EDIT, ("FR-SEC-004",), planner=_plan_enforce_permission_throw),
    FixProviderSpec("frappe.fix.scope-realtime-event", "Scope publish_realtime() event", ActionRisk.REVIEWED_EDIT, ("FR-SEC-006",), planner=_plan_scope_realtime_event),
    FixProviderSpec("frappe.fix.use-test-whitelist", "Remove @frappe.whitelist() from test", ActionRisk.REVIEWED_EDIT, ("FR-SEC-007",), planner=_plan_use_test_whitelist),
    FixProviderSpec("frappe.fix.stringify-exception", "Log traceback safely", ActionRisk.REVIEWED_EDIT, ("FR-SEC-011",), planner=_plan_stringify_exception),
    FixProviderSpec("frappe.fix.annotate-endpoint-parameter", "Annotate whitelisted parameter", ActionRisk.REVIEWED_EDIT, ("FR-SEC-014",), planner=_plan_annotate_endpoint_parameter),
    FixProviderSpec("frappe.fix.restrict-http-methods", "Restrict endpoint to POST", ActionRisk.REVIEWED_EDIT, ("FR-SEC-015",), planner=_plan_restrict_http_methods),
)

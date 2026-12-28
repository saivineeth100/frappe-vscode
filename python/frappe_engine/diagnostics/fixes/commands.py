"""Quick-action providers for custom Frappe bench Click commands (1 action, C10)."""

from __future__ import annotations

import ast

from ...click_commands import find_commands_list_node
from ...spans import SourceSpan
from .edits import ActionPlan, ActionRisk, make_single_file_edit_plan
from .registry import FixContext, FixProviderSpec


def _offset_for_line_col(text: str, lineno: int, col: int) -> int:
    lines = text.splitlines(keepends=True)
    return sum(len(lines[i]) for i in range(max(0, lineno - 1))) + col


def _build_append_edit(text: str, value: ast.expr, func_name: str) -> tuple[SourceSpan, str] | None:
    if not isinstance(value, (ast.List, ast.Tuple)):
        return None
    if value.lineno is None or value.col_offset is None or value.end_lineno is None or value.end_col_offset is None:
        return None

    open_char = "[" if isinstance(value, ast.List) else "("
    close_char = "]" if isinstance(value, ast.List) else ")"
    end_off = _offset_for_line_col(text, value.end_lineno, value.end_col_offset)
    close_pos = end_off - 1
    if close_pos < 0 or text[close_pos] != close_char:
        return None

    if not value.elts:
        insert = f"{func_name}," if isinstance(value, ast.Tuple) else func_name
        return SourceSpan(close_pos, close_pos), insert

    start_off = _offset_for_line_col(text, value.lineno, value.col_offset)
    is_multiline = "\n" in text[start_off:end_off]
    if is_multiline:
        last_elt = value.elts[-1]
        indent = " " * (last_elt.col_offset or 4)
        last_end_off = _offset_for_line_col(text, last_elt.end_lineno or last_elt.lineno, last_elt.end_col_offset or 0)
        between = text[last_end_off:close_pos]
        trailing_comma = "," in between
        if trailing_comma:
            return SourceSpan(close_pos, close_pos), f"{indent}{func_name},\n"
        return SourceSpan(last_end_off, close_pos), f",\n{indent}{func_name},\n"

    last_elt = value.elts[-1]
    last_end_off = _offset_for_line_col(text, last_elt.end_lineno or last_elt.lineno, last_elt.end_col_offset or 0)
    between = text[last_end_off:close_pos]
    sep = " " if "," in between else ", "
    suffix = "," if isinstance(value, ast.Tuple) and open_char == "(" else ""
    return SourceSpan(close_pos, close_pos), f"{sep}{func_name}{suffix}"


def _plan_export_bench_command(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.export-bench-command (FR-CMD-001): add function to `commands = [...]`."""
    func_name = ctx.evidence_fields.get("target")
    if not func_name or not func_name.isidentifier():
        return None

    text = ctx.source.text
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None

    assign = find_commands_list_node(tree)
    if assign is not None and assign.value is not None:
        edit_info = _build_append_edit(text, assign.value, func_name)
        if edit_info is None:
            return None
        span, new_text = edit_info
    else:
        prefix = "" if not text or text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
        span = SourceSpan(len(text), len(text))
        new_text = f"{prefix}commands = [{func_name}]\n"

    return make_single_file_edit_plan(
        action_id="frappe.fix.export-bench-command",
        title=f"Add `{func_name}` to `commands` list",
        risk=ActionRisk.SAFE_LOCAL,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=False,
        fix_all_eligible=False,
        is_preferred=True,
    )


PROVIDERS: tuple[FixProviderSpec, ...] = (
    FixProviderSpec(
        action_id="frappe.fix.export-bench-command",
        title="Export custom bench command in `commands` list",
        risk=ActionRisk.SAFE_LOCAL,
        rule_ids=("FR-CMD-001",),
        fix_all_eligible=False,
        planner=_plan_export_bench_command,
    ),
)

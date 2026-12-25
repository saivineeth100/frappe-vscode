"""Translations, Reports & UX quick-action providers (10 actions, C10)."""

from __future__ import annotations

import re

from ...models import SourceLanguage
from ...spans import SourceSpan
from .edits import ActionPlan, ActionRisk, make_single_file_edit_plan
from .registry import FixContext, FixProviderSpec


def _plan_remove_empty_translation(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    return make_single_file_edit_plan(
        action_id="frappe.fix.remove-empty-translation",
        title="Replace empty translation call with empty string",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text='""',
        needs_confirmation=False,
    )


def _plan_remove_placeholder_wrapper(ctx: FixContext) -> ActionPlan | None:
    key = ctx.evidence_fields.get("key")
    if key is None:
        return None
    span = ctx.finding.primary_span
    return make_single_file_edit_plan(
        action_id="frappe.fix.remove-placeholder-wrapper",
        title="Remove translation wrapper around placeholder-only string",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=repr(key),
        needs_confirmation=False,
    )


def _plan_extract_translation_whitespace(ctx: FixContext) -> ActionPlan | None:
    key = ctx.evidence_fields.get("key")
    if not isinstance(key, str) or not key.strip():
        return None
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    trimmed = key.strip()
    if key not in snippet:
        return None
    new_snippet = snippet.replace(key, trimmed, 1)
    return make_single_file_edit_plan(
        action_id="frappe.fix.extract-translation-whitespace",
        title="Trim boundary whitespace inside translation string",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_snippet,
        needs_confirmation=False,
    )


def _plan_format_python_after_translation(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.format-python-after-translation (FR-TR-004, F059): _(f'Hi {x}') -> _('Hi {0}').format(x)."""
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    m = re.match(r"((?:frappe\.)?_)\s*\(\s*f(['\"])(.*?)\2\s*\)$", snippet)
    if not m:
        return None
    callee, q, body = m.group(1), m.group(2), m.group(3)
    exprs: list[str] = []

    def _repl(match: re.Match[str]) -> str:
        idx = len(exprs)
        exprs.append(match.group(1).strip())
        return f"{{{idx}}}"

    new_body = re.sub(r"\{([^{}]+)\}", _repl, body)
    if not exprs:
        return None
    new_text = f"{callee}({q}{new_body}{q}).format({', '.join(exprs)})"
    return make_single_file_edit_plan(
        action_id="frappe.fix.format-python-after-translation",
        title="Move Python formatting outside _()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=False,
        is_preferred=True,
    )


def _plan_format_js_after_translation(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.format-js-after-translation (FR-TR-005, F059): __(`Hi ${x}`) -> __('Hi {0}', [x])."""
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    m = re.match(r"__\s*\(\s*`([^`]*)`\s*\)$", snippet)
    if not m:
        return None
    exprs: list[str] = []

    def _repl(match: re.Match[str]) -> str:
        idx = len(exprs)
        exprs.append(match.group(1).strip())
        return f"{{{idx}}}"

    new_body = re.sub(r"\$\{([^{}]+)\}", _repl, m.group(1))
    if not exprs:
        return None
    new_text = f'__("{new_body}", [{", ".join(exprs)}])'
    return make_single_file_edit_plan(
        action_id="frappe.fix.format-js-after-translation",
        title="Move JS interpolation to __() placeholder array",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=False,
        is_preferred=True,
    )


def _plan_merge_translation_literal(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    merged = re.sub(r"(['\"])\s*\+\s*\1", "", snippet)
    if merged == snippet:
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.merge-translation-literal",
        title="Merge concatenated string literals inside _()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=merged,
        needs_confirmation=False,
    )


def _plan_wrap_label_translation(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    new_text = re.sub(r"\b([A-Za-z_][A-Za-z0-9_]*\.label)\b", r"_(\1)", snippet)
    if new_text == snippet:
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.wrap-label-translation",
        title="Wrap field label in _()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=False,
    )


def _plan_wrap_report_label(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    fn = "_" if ctx.source.language is SourceLanguage.PYTHON else "__"
    stripped = snippet.strip()
    if len(stripped) >= 2 and stripped[0] in ("'", '"') and stripped[-1] == stripped[0]:
        new_text = f"{fn}({stripped})"
    else:
        m = re.search(r":\s*(['\"][^'\"]+['\"])$", snippet)
        if not m:
            return None
        lit = m.group(1)
        new_text = snippet[: m.start(1)] + f"{fn}({lit})"
    return make_single_file_edit_plan(
        action_id="frappe.fix.wrap-report-label",
        title=f"Wrap report label in {fn}()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=False,
    )


def _strip_translation_call(snippet: str) -> str | None:
    """Remove outer _( ... ) / frappe._( ... ) / __( ... ) wrapper preserving balanced inner expression."""
    m = re.search(r"(?:frappe\.)?__?\(", snippet)
    if not m:
        return None
    open_idx = m.end() - 1
    depth = 0
    in_quote: str | None = None
    escaped = False
    close_idx = -1
    for i in range(open_idx, len(snippet)):
        ch = snippet[i]
        if escaped:
            escaped = False
            continue
        if in_quote is not None:
            if ch == "\\":
                escaped = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in ("'", '"', "`"):
            in_quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                close_idx = i
                break
    if close_idx == -1:
        return None
    inner = snippet[open_idx + 1 : close_idx].strip()
    if not inner:
        return None
    return snippet[: m.start()] + inner + snippet[close_idx + 1 :]


def _plan_separate_report_option(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    new_text = _strip_translation_call(snippet)
    if new_text is None or new_text == snippet:
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.separate-report-option",
        title="Remove translation wrapper from report options",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=True,
    )


def _plan_wrap_user_message(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.wrap-user-message (FR-UX-001, FR-UX-002, F060)."""
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    fn = "_" if ctx.source.language is SourceLanguage.PYTHON else "__"
    m = re.search(r"(['\"][^'\"]+['\"])", snippet)
    if not m:
        return None
    lit = m.group(1)
    lit_span = SourceSpan(span.start + m.start(1), span.start + m.end(1))
    return make_single_file_edit_plan(
        action_id="frappe.fix.wrap-user-message",
        title=f"Wrap user-facing text in {fn}()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=lit_span,
        new_text=f"{fn}({lit})",
        needs_confirmation=False,
        is_preferred=True,
    )


PROVIDERS: tuple[FixProviderSpec, ...] = (
    FixProviderSpec("frappe.fix.remove-empty-translation", "Remove empty translation call", ActionRisk.REVIEWED_EDIT, ("FR-TR-001",), planner=_plan_remove_empty_translation),
    FixProviderSpec("frappe.fix.remove-placeholder-wrapper", "Remove placeholder translation wrapper", ActionRisk.REVIEWED_EDIT, ("FR-TR-002",), planner=_plan_remove_placeholder_wrapper),
    FixProviderSpec("frappe.fix.extract-translation-whitespace", "Trim translation boundary whitespace", ActionRisk.REVIEWED_EDIT, ("FR-TR-003",), planner=_plan_extract_translation_whitespace),
    FixProviderSpec("frappe.fix.format-python-after-translation", "Format Python string after _()", ActionRisk.REVIEWED_EDIT, ("FR-TR-004",), planner=_plan_format_python_after_translation),
    FixProviderSpec("frappe.fix.format-js-after-translation", "Format JS string with __() args", ActionRisk.REVIEWED_EDIT, ("FR-TR-005",), planner=_plan_format_js_after_translation),
    FixProviderSpec("frappe.fix.merge-translation-literal", "Merge concatenated translation literals", ActionRisk.REVIEWED_EDIT, ("FR-TR-006",), planner=_plan_merge_translation_literal),
    FixProviderSpec("frappe.fix.wrap-label-translation", "Wrap field label in _()", ActionRisk.REVIEWED_EDIT, ("FR-TR-007",), planner=_plan_wrap_label_translation),
    FixProviderSpec("frappe.fix.wrap-report-label", "Wrap report label in _()/__()" , ActionRisk.REVIEWED_EDIT, ("FR-RP-001",), planner=_plan_wrap_report_label),
    FixProviderSpec("frappe.fix.separate-report-option", "Unwrap business option from _()/__()" , ActionRisk.REVIEWED_EDIT, ("FR-RP-002",), planner=_plan_separate_report_option),
    FixProviderSpec("frappe.fix.wrap-user-message", "Wrap user-facing message in _()/__()" , ActionRisk.REVIEWED_EDIT, ("FR-UX-001", "FR-UX-002"), planner=_plan_wrap_user_message),
)

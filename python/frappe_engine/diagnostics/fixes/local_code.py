"""APIs, Quality & Correctness local quick-action providers (14 actions, C10)."""

from __future__ import annotations

import re

from ...spans import SourceSpan
from .edits import ActionPlan, ActionRisk, make_single_file_edit_plan
from .registry import FixContext, FixProviderSpec

_RAW_CACHE_TO_SCOPED = {
    "get": "get_value",
    "set": "set_value",
    "delete": "delete_value",
}


def _plan_replace_compatible_api(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.replace-compatible-api (FR-API-001, FR-API-002) — certified Fix All."""
    callee = ctx.evidence_fields.get("callee")
    replacement = ctx.evidence_fields.get("replacement")
    if not callee or not replacement or callee == replacement:
        return None
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    idx = snippet.find(callee)
    if idx == -1:
        return None
    target_span = SourceSpan(span.start + idx, span.start + idx + len(callee))
    return make_single_file_edit_plan(
        action_id="frappe.fix.replace-compatible-api",
        title=f"Replace `{callee}` with `{replacement}`",
        risk=ActionRisk.SAFE_LOCAL,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=target_span,
        new_text=replacement,
        needs_confirmation=False,
        fix_all_eligible=True,
        is_preferred=True,
    )


def _plan_rename_keyword(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.rename-keyword (FR-API-003) — certified Fix All."""
    old_kw = ctx.evidence_fields.get("target")
    new_kw = ctx.evidence_fields.get("replacement")
    if not old_kw or not new_kw or old_kw == new_kw:
        return None
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    m = re.search(rf"\b{re.escape(old_kw)}\s*=", snippet)
    if not m:
        return None
    kw_span = SourceSpan(span.start + m.start(), span.start + m.start() + len(old_kw))
    return make_single_file_edit_plan(
        action_id="frappe.fix.rename-keyword",
        title=f"Rename keyword argument `{old_kw}` to `{new_kw}`",
        risk=ActionRisk.SAFE_LOCAL,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=kw_span,
        new_text=new_kw,
        needs_confirmation=False,
        fix_all_eligible=True,
        is_preferred=True,
    )


def _plan_replace_call_target(ctx: FixContext) -> ActionPlan | None:
    old = ctx.evidence_fields.get("target")
    new = ctx.candidate_choice
    if not old or not new or old == new:
        return None
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    idx = snippet.find(old)
    if idx == -1:
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.replace-call-target",
        title=f"Replace callable target with `{new}`",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(span.start + idx, span.start + idx + len(old)),
        new_text=new,
        needs_confirmation=True,
    )


def _plan_supply_required_arguments(ctx: FixContext) -> ActionPlan | None:
    missing = ctx.evidence_fields.get("target")
    if not missing or not ctx.candidate_choice:
        return None
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    if not snippet.endswith(")"):
        return None
    insert_pos = span.end - 1
    prefix = "" if snippet[:-1].rstrip().endswith("(") else ", "
    return make_single_file_edit_plan(
        action_id="frappe.fix.supply-required-arguments",
        title=f"Supply required argument(s): {missing}",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(insert_pos, insert_pos),
        new_text=f"{prefix}{ctx.candidate_choice}",
        needs_confirmation=True,
    )


def _plan_add_fixture_filter(ctx: FixContext) -> ActionPlan | None:
    dt = ctx.evidence_fields.get("doctype")
    if not dt:
        return None
    span = ctx.finding.primary_span
    line_start = ctx.source.text.rfind("\n", 0, span.start) + 1
    line_end = ctx.source.text.find("\n", span.end)
    if line_end == -1:
        line_end = len(ctx.source.text)
    line = ctx.source.text[line_start:line_end]
    for q in ('"', "'"):
        needle = f"{q}{dt}{q}"
        idx = line.find(needle)
        if idx != -1 and '"dt"' not in line and "'dt'" not in line:
            return make_single_file_edit_plan(
                action_id="frappe.fix.add-fixture-filter",
                title=f"Add filters clause to '{dt}' fixture",
                risk=ActionRisk.REVIEWED_EDIT,
                rule_id=ctx.finding.rule_id,
                file_path=ctx.file_path,
                version=ctx.editor_version,
                smap=ctx.source_map,
                span=SourceSpan(line_start + idx, line_start + idx + len(needle)),
                new_text=f'{{"dt": "{dt}", "filters": []}}',
                needs_confirmation=True,
            )
    return None


def _scan_js_call_args(text: str, open_paren: int) -> tuple[int, list[str]] | None:
    """Find matching ')' for JS call starting at open_paren and split top-level arguments."""
    if open_paren < 0 or open_paren >= len(text) or text[open_paren] != "(":
        return None
    depth_paren = 0
    depth_brack = 0
    depth_brace = 0
    quote: str | None = None
    i = open_paren + 1
    arg_start = i
    args: list[str] = []
    n = len(text)
    while i < n:
        ch = text[i]
        if quote is not None:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            nl = text.find("\n", i + 2)
            if nl == -1:
                return None
            i = nl + 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end_c = text.find("*/", i + 2)
            if end_c == -1:
                return None
            i = end_c + 2
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            i += 1
            continue
        if ch == "(":
            depth_paren += 1
        elif ch == ")":
            if depth_paren == 0 and depth_brack == 0 and depth_brace == 0:
                args.append(text[arg_start:i].strip())
                return i, args
            depth_paren -= 1
        elif ch == "[":
            depth_brack += 1
        elif ch == "]":
            depth_brack -= 1
        elif ch == "{":
            depth_brace += 1
        elif ch == "}":
            depth_brace -= 1
        elif ch == "," and depth_paren == 0 and depth_brack == 0 and depth_brace == 0:
            args.append(text[arg_start:i].strip())
            arg_start = i + 1
        i += 1
    return None


def _plan_use_includes(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.use-includes (FR-QL-002): in_list(arr, item) -> arr.includes(item)."""
    span = ctx.finding.primary_span
    text = ctx.source.text
    m_head = re.match(r"in_list\s*\(", text[span.start :])
    if not m_head:
        return None
    open_paren = span.start + m_head.end() - 1
    scanned = _scan_js_call_args(text, open_paren)
    if scanned is None:
        return None
    close_paren, args = scanned
    if len(args) != 2 or not args[0] or not args[1]:
        return None
    arr_expr, item_expr = args[0], args[1]
    target_span = SourceSpan(span.start, close_paren + 1)
    return make_single_file_edit_plan(
        action_id="frappe.fix.use-includes",
        title="Convert in_list() to .includes()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=target_span,
        new_text=f"{arr_expr}.includes({item_expr})",
        needs_confirmation=False,
        is_preferred=True,
    )


def _plan_unwrap_get_doc_dict(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    m = re.search(r"['\"]doctype['\"]\s*:\s*([^,}]+).*?['\"]name['\"]\s*:\s*([^,}]+)", snippet, re.DOTALL)
    if not m:
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.unwrap-get-doc-dict",
        title="Unwrap frappe.get_doc(doctype, name)",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=f"frappe.get_doc({m.group(1).strip()}, {m.group(2).strip()})",
        needs_confirmation=False,
    )


def _plan_remove_debug_argument(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    new_text = re.sub(r",\s*debug\s*=\s*(?:True|1)\b", "", snippet)
    if new_text == snippet:
        new_text = re.sub(r"\bdebug\s*=\s*(?:True|1)\s*,?\s*", "", snippet)
    if new_text == snippet:
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.remove-debug-argument",
        title="Remove debug=True argument",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=False,
    )


def _plan_replace_cache_method(ctx: FixContext) -> ActionPlan | None:
    callee = ctx.evidence_fields.get("callee") or ""
    method = callee.rsplit(".", 1)[-1]
    replacement = _RAW_CACHE_TO_SCOPED.get(method)
    if not replacement:
        return None
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    new_text = snippet.replace(f".{method}(", f".{replacement}(", 1)
    return make_single_file_edit_plan(
        action_id="frappe.fix.replace-cache-method",
        title=f"Use site-scoped frappe.cache().{replacement}()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=True,
    )


def _plan_remove_duplicate_key(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    line_start = ctx.source.text.rfind("\n", 0, span.start) + 1
    line_end = ctx.source.text.find("\n", span.end)
    if line_end == -1:
        line_end = len(ctx.source.text)
    else:
        line_end += 1
    return make_single_file_edit_plan(
        action_id="frappe.fix.remove-duplicate-key",
        title="Remove duplicate dictionary key entry",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(line_start, line_end),
        new_text="",
        needs_confirmation=True,
    )


def _plan_use_local_proxy(ctx: FixContext) -> ActionPlan | None:
    target = ctx.evidence_fields.get("target")
    if not target:
        return None
    span = ctx.finding.primary_span
    snippet = re.sub(r"\s+", " ", ctx.source.text[span.start : span.end]).strip()
    return make_single_file_edit_plan(
        action_id="frappe.fix.use-local-proxy",
        title=f"Replace LocalProxy overwrite of `{target}` with safe placeholder",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=f"pass  # FIXME: do not overwrite {target} ({snippet})",
        needs_confirmation=True,
    )


def _plan_keyword_orderby(ctx: FixContext) -> ActionPlan | None:
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    new_text = re.sub(
        r",\s*['\"]desc['\"]", ", order=Order.desc", snippet, flags=re.IGNORECASE
    )
    new_text = re.sub(
        r",\s*['\"]asc['\"]", ", order=Order.asc", new_text, flags=re.IGNORECASE
    )
    if new_text == snippet:
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.keyword-orderby",
        title="Use Order.asc / Order.desc in .orderby()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=False,
    )


def _plan_replace_cur_frm(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.replace-cur-frm (FR-CR-008): cur_frm -> frm."""
    span = ctx.finding.primary_span
    if ctx.source.text[span.start : span.end] != "cur_frm":
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.replace-cur-frm",
        title="Replace `cur_frm` with `frm`",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text="frm",
        needs_confirmation=False,
        is_preferred=True,
    )


def _plan_use_fresh_document(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.use-fresh-document (FR-CR-011): frappe.get_cached_doc -> frappe.get_doc."""
    text = ctx.source.text
    idx = text.rfind("frappe.get_cached_doc", 0, ctx.finding.primary_span.start)
    if idx == -1:
        return None
    return make_single_file_edit_plan(
        action_id="frappe.fix.use-fresh-document",
        title="Use `frappe.get_doc()` instead of `frappe.get_cached_doc()`",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(idx, idx + len("frappe.get_cached_doc")),
        new_text="frappe.get_doc",
        needs_confirmation=True,
    )


PROVIDERS: tuple[FixProviderSpec, ...] = (
    FixProviderSpec("frappe.fix.replace-compatible-api", "Replace with compatible API", ActionRisk.SAFE_LOCAL, ("FR-API-001", "FR-API-002"), fix_all_eligible=True, planner=_plan_replace_compatible_api),
    FixProviderSpec("frappe.fix.rename-keyword", "Rename deprecated keyword argument", ActionRisk.SAFE_LOCAL, ("FR-API-003",), fix_all_eligible=True, planner=_plan_rename_keyword),
    FixProviderSpec("frappe.fix.replace-call-target", "Replace callable target", ActionRisk.REVIEWED_EDIT, ("FR-API-004", "FR-API-005", "FR-API-006"), planner=_plan_replace_call_target),
    FixProviderSpec("frappe.fix.supply-required-arguments", "Supply required arguments", ActionRisk.REVIEWED_EDIT, ("FR-API-007",), planner=_plan_supply_required_arguments),
    FixProviderSpec("frappe.fix.add-fixture-filter", "Add filter to fixture", ActionRisk.REVIEWED_EDIT, ("FR-FX-001",), planner=_plan_add_fixture_filter),
    FixProviderSpec("frappe.fix.use-includes", "Use .includes() instead of in_list()", ActionRisk.REVIEWED_EDIT, ("FR-QL-002",), planner=_plan_use_includes),
    FixProviderSpec("frappe.fix.unwrap-get-doc-dict", "Unwrap frappe.get_doc dict", ActionRisk.REVIEWED_EDIT, ("FR-QL-003",), planner=_plan_unwrap_get_doc_dict),
    FixProviderSpec("frappe.fix.remove-debug-argument", "Remove debug=True argument", ActionRisk.REVIEWED_EDIT, ("FR-QL-006",), planner=_plan_remove_debug_argument),
    FixProviderSpec("frappe.fix.replace-cache-method", "Use site-scoped cache method", ActionRisk.REVIEWED_EDIT, ("FR-CR-002",), planner=_plan_replace_cache_method),
    FixProviderSpec("frappe.fix.remove-duplicate-key", "Remove duplicate dictionary key", ActionRisk.REVIEWED_EDIT, ("FR-CR-004",), planner=_plan_remove_duplicate_key),
    FixProviderSpec("frappe.fix.use-local-proxy", "Do not overwrite LocalProxy", ActionRisk.REVIEWED_EDIT, ("FR-CR-006",), planner=_plan_use_local_proxy),
    FixProviderSpec("frappe.fix.keyword-orderby", "Use Order enum in .orderby()", ActionRisk.REVIEWED_EDIT, ("FR-CR-007",), planner=_plan_keyword_orderby),
    FixProviderSpec("frappe.fix.replace-cur-frm", "Replace cur_frm with frm", ActionRisk.REVIEWED_EDIT, ("FR-CR-008",), planner=_plan_replace_cur_frm),
    FixProviderSpec("frappe.fix.use-fresh-document", "Use frappe.get_doc() for mutable doc", ActionRisk.REVIEWED_EDIT, ("FR-CR-011",), planner=_plan_use_fresh_document),
)

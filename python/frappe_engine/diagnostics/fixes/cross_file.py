"""Cross-file patch & environment quick-action providers (4 actions, needsConfirmation=True, C10)."""

from __future__ import annotations

import pathlib

from ...spans import SourceSpan
from .edits import (
    HOST_APPLY_ACTION_COMMAND,
    ActionKind,
    ActionPlan,
    ActionRisk,
    CommandDescriptor,
    CreateFileOp,
    Utf16Position,
    Utf16Range,
    VersionedTextEdit,
    WorkspaceEditPlan,
    make_single_file_edit_plan,
)
from .registry import FixContext, FixProviderSpec


def _is_valid_module_id(module_id: str) -> list[str] | None:
    if not module_id or "/" in module_id or "\\" in module_id or any(ch.isspace() for ch in module_id):
        return None
    parts = module_id.split(".")
    if len(parts) < 2 or not all(p.isidentifier() for p in parts):
        return None
    return parts


def _plan_scaffold_patch(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.scaffold-patch (FR-PT-001, F061): create missing patch Python file exclusively."""
    module_id = ctx.evidence_fields.get("module")
    if not module_id or not ctx.source.canonical_path:
        return None
    parts = _is_valid_module_id(module_id)
    if parts is None:
        return None
    # patches.txt lives at <app_root>/<app_name>/patches.txt; parent.parent is <app_root>
    app_root = pathlib.PurePosixPath(ctx.source.canonical_path.replace("\\", "/")).parent.parent
    target_pure = app_root.joinpath(*parts).with_suffix(".py")
    if not str(target_pure).startswith(str(app_root) + "/"):
        return None
    target_path = str(target_pure)

    # Never prepend into an already-existing file.
    if ctx.lookup is not None:
        if hasattr(ctx.lookup, "file_exists") and ctx.lookup.file_exists(target_path):
            return None
        if hasattr(ctx.lookup, "get_file_text") and ctx.lookup.get_file_text(target_path) is not None:
            return None

    content = (
        "import frappe\n\n\n"
        "def execute():\n"
        f'\t"""Patch: {module_id}."""\n'
        "\tpass\n"
    )
    return ActionPlan(
        action_id="frappe.fix.scaffold-patch",
        title=f"Create patch module `{module_id}`",
        kind=ActionKind.EDIT,
        risk=ActionRisk.RESOURCE_EDIT,
        rule_id=ctx.finding.rule_id,
        edit=WorkspaceEditPlan(
            create_files=(CreateFileOp(file_path=target_path, content=content, ignore_if_exists=False),),
            text_edits=(
                VersionedTextEdit(
                    file_path=target_path,
                    version=None,
                    range_utf16=Utf16Range(Utf16Position(0, 0), Utf16Position(0, 0)),
                    span=SourceSpan(0, 0),
                    new_text=content,
                ),
            ),
            annotation_label=f"Create patch module {module_id}",
            needs_confirmation=True,
        ),
        needs_confirmation=True,
    )


def _plan_register_patch(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.register-patch (FR-PT-003): append unregistered patch module to patches.txt."""
    module_id = ctx.evidence_fields.get("module")
    if not module_id or not ctx.source.canonical_path or not ctx.app_name:
        return None
    if _is_valid_module_id(module_id) is None:
        return None
    # Derive <app_root>/<app_name>/patches.txt from current patch module path
    p = pathlib.PurePosixPath(ctx.source.canonical_path.replace("\\", "/"))
    parts = list(p.parts)
    if ctx.app_name not in parts:
        return None
    idx = len(parts) - 1 - parts[::-1].index(ctx.app_name)
    patches_txt = str(pathlib.PurePosixPath(*parts[: idx + 1]) / "patches.txt")

    existing_text: str | None = None
    if ctx.lookup is not None and hasattr(ctx.lookup, "get_file_text"):
        existing_text = ctx.lookup.get_file_text(patches_txt)

    if existing_text:
        from ...spans import SourceMap

        smap = SourceMap(existing_text)
        requested_section = (ctx.evidence_fields.get("section") or "").strip().strip("[]")
        lines = existing_text.splitlines(keepends=True)

        insert_offset: int | None = None
        if requested_section:
            header_token = f"[{requested_section}]"
            offset_cursor = 0
            in_target = False
            last_content_end: int | None = None
            for ln in lines:
                stripped = ln.strip()
                if stripped.startswith("[") and stripped.endswith("]"):
                    if in_target:
                        insert_offset = last_content_end if last_content_end is not None else offset_cursor
                        break
                    if stripped == header_token:
                        in_target = True
                        last_content_end = offset_cursor + len(ln)
                elif in_target and stripped:
                    last_content_end = offset_cursor + len(ln)
                offset_cursor += len(ln)
            if in_target and insert_offset is None:
                insert_offset = last_content_end if last_content_end is not None else len(existing_text)

        if insert_offset is None:
            insert_offset = len(existing_text)

        before_slice = existing_text[:insert_offset]
        prefix = "" if (not before_slice or before_slice.endswith(("\n", "\r"))) else "\n"
        new_text = f"{prefix}{module_id}\n"
        insert_span = SourceSpan(insert_offset, insert_offset)
        from .edits import span_to_utf16_range

        insert_pos = span_to_utf16_range(smap, insert_span).start
    else:
        insert_pos = Utf16Position(0, 0)
        insert_span = SourceSpan(0, 0)
        new_text = f"{module_id}\n"

    return ActionPlan(
        action_id="frappe.fix.register-patch",
        title=f"Register `{module_id}` in patches.txt",
        kind=ActionKind.EDIT,
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        edit=WorkspaceEditPlan(
            text_edits=(
                VersionedTextEdit(
                    file_path=patches_txt,
                    version=None,
                    range_utf16=Utf16Range(insert_pos, insert_pos),
                    span=insert_span,
                    new_text=new_text,
                ),
            ),
            annotation_label=f"Register {module_id} in patches.txt",
            needs_confirmation=True,
        ),
        needs_confirmation=True,
    )


def _plan_correct_patch_section(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.correct-patch-section (FR-PT-004): fix invalid section header."""
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end].strip()
    if not snippet.startswith("["):
        return None
    replacement = ctx.candidate_choice or (
        "[pre_model_sync]" if "pre" in snippet.lower() else "[post_model_sync]"
    )
    return make_single_file_edit_plan(
        action_id="frappe.fix.correct-patch-section",
        title=f"Replace section header with `{replacement}`",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=replacement,
        needs_confirmation=True,
    )


def _plan_install_app(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.install-app (FR-DT-001, F051): Tier-2 confirmed host command descriptor."""
    target_app = ctx.candidate_choice
    if not target_app or not ctx.site_name:
        return None
    cli_preview = f"bench --site {ctx.site_name} install-app {target_app}"
    return ActionPlan(
        action_id="frappe.fix.install-app",
        title=f"Install app '{target_app}' on site '{ctx.site_name}'",
        kind=ActionKind.COMMAND,
        risk=ActionRisk.CONFIRMED_COMMAND,
        rule_id=ctx.finding.rule_id,
        command=CommandDescriptor(
            command=HOST_APPLY_ACTION_COMMAND,
            title=f"Install app '{target_app}' on site '{ctx.site_name}'",
            arguments={
                "action_id": "frappe.fix.install-app",
                "actionId": "frappe.fix.install-app",
                "command": cli_preview,
                "app": target_app,
                "site": ctx.site_name,
                "risk": ActionRisk.CONFIRMED_COMMAND.value,
                "needs_confirmation": True,
                "requiresConfirmation": True,
            },
        ),
        needs_confirmation=True,
    )


PROVIDERS: tuple[FixProviderSpec, ...] = (
    FixProviderSpec("frappe.fix.scaffold-patch", "Create missing patch module", ActionRisk.RESOURCE_EDIT, ("FR-PT-001",), planner=_plan_scaffold_patch),
    FixProviderSpec("frappe.fix.register-patch", "Register patch in patches.txt", ActionRisk.REVIEWED_EDIT, ("FR-PT-003",), planner=_plan_register_patch),
    FixProviderSpec("frappe.fix.correct-patch-section", "Correct patches.txt section header", ActionRisk.REVIEWED_EDIT, ("FR-PT-004",), planner=_plan_correct_patch_section),
    FixProviderSpec("frappe.fix.install-app", "Install missing app on active site", ActionRisk.CONFIRMED_COMMAND, ("FR-DT-001",), planner=_plan_install_app),
)

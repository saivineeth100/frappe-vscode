"""Pure Deterministic Multi-File Scaffold Planner (C28: F005, F071, F072, F073, Fixtures).

Produces reviewed, deterministic file-edit plans (with `needs_confirmation=True` and
LSP `WorkspaceEdit` serialization) via the single read-only route `frappe/scaffolds/prepare`.
Never writes to disk directly; never executes workspace code or bench commands.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import json
import keyword
import os
import re
from typing import Any

from pygls import uris

from .bench_graph import FrappeEngine
from .patches import PatchPhase, parse_patches_document
from .registry import LAYOUT_FIELD_TYPES
from .schema_merger import EffectiveDocType, SchemaMerger
from .security import safe_read_text

_PY_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_VALID_FREQUENCIES = frozenset(
    {
        "all",
        "daily",
        "hourly",
        "weekly",
        "monthly",
        "daily_long",
        "hourly_long",
        "weekly_long",
        "monthly_long",
        "cron",
    }
)
_NUMERIC_FIELDTYPES = frozenset({"Int", "Float", "Currency", "Percent", "Rating"})
_STRING_FIELDTYPES = frozenset(
    {
        "Data",
        "Small Text",
        "Text",
        "Long Text",
        "Text Editor",
        "Code",
        "HTML Editor",
        "Markdown Editor",
        "Link",
        "Dynamic Link",
        "Date",
        "Datetime",
        "Time",
        "Duration",
        "Color",
        "Read Only",
        "Password",
        "Phone",
        "Autocomplete",
        "Barcode",
        "Icon",
        "Attach",
        "Attach Image",
        "Signature",
    }
)


class ScaffoldKind(StrEnum):
    NEW_PATCH = "new_patch"
    WHITELISTED_API = "whitelisted_api"
    SCHEDULED_JOB = "scheduled_job"
    TYPESCRIPT_INTERFACE = "typescript_interface"
    FIXTURES_SNIPPET = "fixtures_snippet"


class ScaffoldOpKind(StrEnum):
    CREATE = "create"
    EDIT = "edit"


@dataclass(frozen=True, slots=True)
class ScaffoldFileOp:
    """Single deterministic file operation in a scaffold plan."""

    op_kind: ScaffoldOpKind
    file_path: str
    new_text: str
    description: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "op_kind": self.op_kind.value,
            "file_path": self.file_path,
            "uri": uris.from_fs_path(self.file_path) or self.file_path,
            "new_text": self.new_text,
            "description": self.description,
        }


@dataclass(frozen=True, slots=True)
class ScaffoldPlan:
    """Pure, deterministic result of `prepare_scaffold_plan`."""

    kind: ScaffoldKind
    ok: bool
    needs_confirmation: bool = True
    summary: str = ""
    operations: tuple[ScaffoldFileOp, ...] = ()
    preview_text: str | None = None
    clipboard_text: str | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "ok": self.ok,
            "needs_confirmation": self.needs_confirmation,
            "summary": self.summary,
            "operations": [op.to_dict() for op in self.operations],
            "preview_text": self.preview_text,
            "clipboard_text": self.clipboard_text,
            "error": self.error,
            "change_annotation": {
                "label": self.summary or f"Frappe scaffold ({self.kind.value})",
                "needsConfirmation": self.needs_confirmation,
            },
        }


def _is_valid_python_ident(name: str) -> bool:
    return bool(name and _PY_IDENT_RE.match(name) and not keyword.iskeyword(name))


def _sanitize_module_segment(raw: str) -> str | None:
    seg = re.sub(r"[^A-Za-z0-9_]+", "_", (raw or "").strip().lower()).strip("_")
    if not _is_valid_python_ident(seg):
        return None
    return seg


def _app_package_dir(engine: FrappeEngine, app_name: str) -> tuple[str | None, tuple[str, ...]]:
    snap = engine.get_snapshot()
    app_root = snap.discovery.app_paths.get(app_name)
    if not app_root:
        return None, ()
    pkg_dir = os.path.join(app_root, app_name)
    if not os.path.isdir(pkg_dir):
        return None, ()
    roots = tuple(dict.fromkeys([r for r in (snap.discovery.bench_root, app_root) if r]))
    return pkg_dir, roots


def _ts_interface_name(doctype_name: str) -> str:
    parts = re.findall(r"[A-Za-z0-9]+", doctype_name)
    if not parts:
        return "FrappeDocument"
    name = "".join(p[:1].upper() + p[1:] for p in parts)
    if name[0].isdigit():
        name = "Doc" + name
    return name


# ---------------------------------------------------------------------------
# F005: New Patch Scaffold
# ---------------------------------------------------------------------------


def _plan_new_patch(engine: FrappeEngine, params: dict[str, Any]) -> ScaffoldPlan:
    app_name = str(params.get("app") or "").strip()
    version_seg = _sanitize_module_segment(str(params.get("version") or "v1"))
    patch_seg = _sanitize_module_segment(str(params.get("name") or ""))
    phase_raw = str(params.get("phase") or PatchPhase.POST_MODEL_SYNC.value).strip()

    if not app_name:
        return ScaffoldPlan(ScaffoldKind.NEW_PATCH, False, error="Target app is required.")
    if not version_seg:
        return ScaffoldPlan(ScaffoldKind.NEW_PATCH, False, error="Invalid patch version segment.")
    if not patch_seg:
        return ScaffoldPlan(
            ScaffoldKind.NEW_PATCH,
            False,
            error="Invalid patch name; must be a valid Python identifier (not a keyword).",
        )
    try:
        phase = PatchPhase(phase_raw)
    except ValueError:
        return ScaffoldPlan(
            ScaffoldKind.NEW_PATCH,
            False,
            error=f"Unsupported patch phase `{phase_raw}`.",
        )

    pkg_dir, roots = _app_package_dir(engine, app_name)
    if not pkg_dir:
        return ScaffoldPlan(
            ScaffoldKind.NEW_PATCH, False, error=f"App `{app_name}` is not indexed in this bench."
        )

    dotted_module = f"{app_name}.patches.{version_seg}.{patch_seg}"
    patches_txt_path = os.path.join(pkg_dir, "patches.txt")
    existing_patches_text = ""
    if os.path.isfile(patches_txt_path):
        existing_patches_text = safe_read_text(patches_txt_path, roots)
        parsed = parse_patches_document(existing_patches_text)
        for entry in parsed.entries:
            if entry.module_identity == dotted_module:
                return ScaffoldPlan(
                    ScaffoldKind.NEW_PATCH,
                    False,
                    error=f"Patch `{dotted_module}` is already registered in patches.txt.",
                )

    ops: list[ScaffoldFileOp] = []
    patches_pkg = os.path.join(pkg_dir, "patches")
    version_pkg = os.path.join(patches_pkg, version_seg)
    for init_dir in (patches_pkg, version_pkg):
        init_file = os.path.join(init_dir, "__init__.py")
        if not os.path.exists(init_file):
            ops.append(
                ScaffoldFileOp(
                    op_kind=ScaffoldOpKind.CREATE,
                    file_path=init_file,
                    new_text="",
                    description=f"Create package marker {os.path.relpath(init_file, pkg_dir)}",
                )
            )

    patch_file = os.path.join(version_pkg, f"{patch_seg}.py")
    if os.path.exists(patch_file):
        return ScaffoldPlan(
            ScaffoldKind.NEW_PATCH,
            False,
            error=f"Patch file already exists: {patch_file}",
        )

    stub = (
        "import frappe\n\n\n"
        "def execute():\n"
        f'\t"""Patch: {dotted_module}."""\n'
        "\tpass\n"
    )
    ops.append(
        ScaffoldFileOp(
            op_kind=ScaffoldOpKind.CREATE,
            file_path=patch_file,
            new_text=stub,
            description=f"Create patch module {dotted_module}",
        )
    )

    header = f"[{phase.value}]"
    if not existing_patches_text:
        updated_patches = (
            "[pre_model_sync]\n"
            + (f"{dotted_module}\n" if phase == PatchPhase.PRE_MODEL_SYNC else "")
            + "\n[post_model_sync]\n"
            + (f"{dotted_module}\n" if phase == PatchPhase.POST_MODEL_SYNC else "")
        )
    else:
        lines = existing_patches_text.splitlines(keepends=True)
        inserted = False
        out_lines: list[str] = []
        in_target_section = False
        for ln in lines:
            stripped = ln.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                if in_target_section and not inserted:
                    out_lines.append(f"{dotted_module}\n")
                    inserted = True
                in_target_section = stripped == header
            out_lines.append(ln)
        if in_target_section and not inserted:
            if out_lines and not out_lines[-1].endswith("\n"):
                out_lines[-1] = out_lines[-1] + "\n"
            out_lines.append(f"{dotted_module}\n")
            inserted = True
        if not inserted:
            if out_lines and not out_lines[-1].endswith("\n"):
                out_lines[-1] = out_lines[-1] + "\n"
            out_lines.append(f"\n{header}\n{dotted_module}\n")
        updated_patches = "".join(out_lines)

    ops.append(
        ScaffoldFileOp(
            op_kind=ScaffoldOpKind.EDIT if os.path.isfile(patches_txt_path) else ScaffoldOpKind.CREATE,
            file_path=patches_txt_path,
            new_text=updated_patches,
            description=f"Register {dotted_module} under {header} in patches.txt",
        )
    )

    return ScaffoldPlan(
        kind=ScaffoldKind.NEW_PATCH,
        ok=True,
        needs_confirmation=True,
        summary=f"Create patch {dotted_module} ({phase.value})",
        operations=tuple(ops),
        preview_text=stub,
    )


# ---------------------------------------------------------------------------
# F071: Whitelisted API Pair Scaffold
# ---------------------------------------------------------------------------


def _plan_whitelisted_api(engine: FrappeEngine, params: dict[str, Any]) -> ScaffoldPlan:
    app_name = str(params.get("app") or "").strip()
    module_seg = _sanitize_module_segment(str(params.get("module") or "api"))
    func_name = str(params.get("function_name") or "").strip()
    allow_guest = bool(params.get("allow_guest", False))

    if not app_name or not module_seg:
        return ScaffoldPlan(ScaffoldKind.WHITELISTED_API, False, error="Valid app and module are required.")
    if not _is_valid_python_ident(func_name):
        return ScaffoldPlan(
            ScaffoldKind.WHITELISTED_API,
            False,
            error=f"Invalid Python function name `{func_name}`.",
        )

    pkg_dir, roots = _app_package_dir(engine, app_name)
    if not pkg_dir:
        return ScaffoldPlan(
            ScaffoldKind.WHITELISTED_API, False, error=f"App `{app_name}` is not indexed in this bench."
        )

    target_py = os.path.join(pkg_dir, f"{module_seg}.py")
    existing_text = ""
    if os.path.isfile(target_py):
        existing_text = safe_read_text(target_py, roots)
        if re.search(rf"^\s*def\s+{re.escape(func_name)}\s*\(", existing_text, re.MULTILINE):
            return ScaffoldPlan(
                ScaffoldKind.WHITELISTED_API,
                False,
                error=f"Function `{func_name}` already exists in {target_py}.",
            )

    decorator = "@frappe.whitelist(allow_guest=True)" if allow_guest else "@frappe.whitelist()"
    doc_note = (
        "Public guest endpoint - validate inputs and restrict returned fields strictly."
        if allow_guest
        else "Authenticated endpoint - verify document permissions before reading or mutating data."
    )
    stub_block = (
        f"{decorator}\n"
        f"def {func_name}(name: str) -> dict:\n"
        f'\t"""{doc_note}"""\n'
        '\treturn {"name": name}\n'
    )
    if existing_text:
        sep = "\n\n" if existing_text.endswith("\n") else "\n\n\n"
        new_file_text = existing_text + sep + stub_block
        op_kind = ScaffoldOpKind.EDIT
    else:
        new_file_text = "import frappe\n\n\n" + stub_block
        op_kind = ScaffoldOpKind.CREATE

    dotted_path = f"{app_name}.{module_seg}.{func_name}"
    js_snippet = (
        f"/**\n"
        f" * @param {{{{ name: string }}}} args\n"
        f" * @returns {{Promise<{{ name: string }}>}}\n"
        f" */\n"
        f'const result = await frappe.xcall("{dotted_path}", {{\n'
        f"\tname: frm.doc.name,\n"
        f"}});\n"
    )

    return ScaffoldPlan(
        kind=ScaffoldKind.WHITELISTED_API,
        ok=True,
        needs_confirmation=True,
        summary=f"Create whitelisted API `{dotted_path}` + JS client snippet",
        operations=(
            ScaffoldFileOp(
                op_kind=op_kind,
                file_path=target_py,
                new_text=new_file_text,
                description=f"Add {dotted_path} to {os.path.relpath(target_py, pkg_dir)}",
            ),
        ),
        preview_text=stub_block,
        clipboard_text=js_snippet,
    )


# ---------------------------------------------------------------------------
# F072: Scheduler Job Helper Scaffold
# ---------------------------------------------------------------------------


def _plan_scheduled_job(engine: FrappeEngine, params: dict[str, Any]) -> ScaffoldPlan:
    app_name = str(params.get("app") or "").strip()
    module_seg = _sanitize_module_segment(str(params.get("module") or "tasks"))
    func_name = str(params.get("function_name") or "").strip()
    frequency = str(params.get("frequency") or "daily").strip()
    cron_expr = str(params.get("cron_expression") or "0 3 * * *").strip()

    if not app_name or not module_seg or not _is_valid_python_ident(func_name):
        return ScaffoldPlan(
            ScaffoldKind.SCHEDULED_JOB,
            False,
            error="Valid app, module, and Python function name are required.",
        )
    if frequency not in _VALID_FREQUENCIES:
        return ScaffoldPlan(
            ScaffoldKind.SCHEDULED_JOB,
            False,
            error=f"Unsupported scheduler frequency `{frequency}`.",
        )
    if frequency == "cron" and len(cron_expr.split()) != 5:
        return ScaffoldPlan(
            ScaffoldKind.SCHEDULED_JOB,
            False,
            error=f"Invalid 5-field cron expression `{cron_expr}`.",
        )

    pkg_dir, roots = _app_package_dir(engine, app_name)
    if not pkg_dir:
        return ScaffoldPlan(
            ScaffoldKind.SCHEDULED_JOB, False, error=f"App `{app_name}` is not indexed in this bench."
        )

    dotted_handler = f"{app_name}.{module_seg}.{func_name}"
    target_py = os.path.join(pkg_dir, f"{module_seg}.py")
    existing_py = safe_read_text(target_py, roots) if os.path.isfile(target_py) else ""
    handler_stub = (
        f"def {func_name}():\n"
        f'\t"""Scheduled job ({frequency}): {dotted_handler}."""\n'
        "\tpass\n"
    )
    if existing_py:
        if re.search(rf"^\s*def\s+{re.escape(func_name)}\s*\(", existing_py, re.MULTILINE):
            return ScaffoldPlan(
                ScaffoldKind.SCHEDULED_JOB,
                False,
                error=f"Handler `{func_name}` already exists in {target_py}.",
            )
        new_py = existing_py + ("\n\n" if existing_py.endswith("\n") else "\n\n\n") + handler_stub
        py_op = ScaffoldOpKind.EDIT
    else:
        new_py = "import frappe\n\n\n" + handler_stub
        py_op = ScaffoldOpKind.CREATE

    hooks_path = os.path.join(pkg_dir, "hooks.py")
    if not os.path.isfile(hooks_path):
        return ScaffoldPlan(
            ScaffoldKind.SCHEDULED_JOB, False, error=f"Missing hooks.py in `{app_name}`."
        )
    hooks_text = safe_read_text(hooks_path, roots)
    if dotted_handler in hooks_text:
        return ScaffoldPlan(
            ScaffoldKind.SCHEDULED_JOB,
            False,
            error=f"Scheduled job `{dotted_handler}` is already referenced in hooks.py.",
        )

    # Additive insertion into existing scheduler_events literal dict preserving comments
    if "scheduler_events" in hooks_text:
        freq_pattern = re.compile(rf'(["\']{re.escape(frequency)}["\']\s*:\s*\[)')
        m = freq_pattern.search(hooks_text)
        if m and frequency != "cron":
            insert_pos = m.end()
            updated_hooks = (
                hooks_text[:insert_pos]
                + f'\n        "{dotted_handler}",'
                + hooks_text[insert_pos:]
            )
        else:
            sched_open = re.search(r"scheduler_events\s*=\s*\{", hooks_text)
            if not sched_open:
                return ScaffoldPlan(
                    ScaffoldKind.SCHEDULED_JOB,
                    False,
                    error="Existing scheduler_events in hooks.py is not a simple literal dict.",
                )
            insert_pos = sched_open.end()
            if frequency == "cron":
                snippet = f'\n    "cron": {{"{cron_expr}": ["{dotted_handler}"]}},'
            else:
                snippet = f'\n    "{frequency}": ["{dotted_handler}"],'
            updated_hooks = hooks_text[:insert_pos] + snippet + hooks_text[insert_pos:]
    else:
        if frequency == "cron":
            block = (
                "\nscheduler_events = {\n"
                '    "cron": {\n'
                f'        "{cron_expr}": ["{dotted_handler}"],\n'
                "    },\n"
                "}\n"
            )
        else:
            block = (
                "\nscheduler_events = {\n"
                f'    "{frequency}": [\n'
                f'        "{dotted_handler}",\n'
                "    ],\n"
                "}\n"
            )
        updated_hooks = hooks_text + ("" if hooks_text.endswith("\n") else "\n") + block

    return ScaffoldPlan(
        kind=ScaffoldKind.SCHEDULED_JOB,
        ok=True,
        needs_confirmation=True,
        summary=f"Create scheduled job `{dotted_handler}` ({frequency})",
        operations=(
            ScaffoldFileOp(
                op_kind=py_op,
                file_path=target_py,
                new_text=new_py,
                description=f"Add scheduled handler {dotted_handler}",
            ),
            ScaffoldFileOp(
                op_kind=ScaffoldOpKind.EDIT,
                file_path=hooks_path,
                new_text=updated_hooks,
                description=f"Register {dotted_handler} under scheduler_events['{frequency}']",
            ),
        ),
        preview_text=handler_stub,
    )


# ---------------------------------------------------------------------------
# F073: Deterministic TypeScript Interface Generator (.d.ts)
# ---------------------------------------------------------------------------


def _ts_type_for_field(
    fieldtype: str,
    options: str | None,
    child_interfaces: dict[str, str],
) -> str:
    if fieldtype == "Check":
        return "0 | 1"
    if fieldtype in _NUMERIC_FIELDTYPES:
        return "number"
    if fieldtype == "Select":
        raw_opts = (options or "").splitlines()
        if raw_opts:
            literals = [json.dumps(opt) for opt in raw_opts]
            return " | ".join(literals)
        return "string"
    if fieldtype in ("Table", "Table MultiSelect"):
        if options and options in child_interfaces:
            return f"{child_interfaces[options]}[]"
        return "unknown[]"
    if fieldtype in _STRING_FIELDTYPES:
        return "string"
    if fieldtype == "JSON":
        return "Record<string, unknown> | unknown[]"
    return "unknown"


def _render_interface_block(
    eff: EffectiveDocType,
    iface_name: str,
    child_interfaces: dict[str, str],
) -> str:
    lines = [
        f"// Generated by Frappe VS Code for DocType: {eff.name} ({eff.app_name})",
        f"export interface {iface_name} {{",
        '  "name"?: string | null;',
        '  "owner"?: string | null;',
        '  "creation"?: string | null;',
        '  "modified"?: string | null;',
        '  "docstatus"?: 0 | 1 | 2 | null;',
    ]
    for fname, fobj in eff.fields.items():
        if fobj.fieldtype in LAYOUT_FIELD_TYPES:
            continue
        ts_type = _ts_type_for_field(fobj.fieldtype, fobj.options, child_interfaces)
        key_escaped = json.dumps(fname)
        lines.append(f"  {key_escaped}?: {ts_type} | null;")
    lines.append("}")
    return "\n".join(lines)


def _plan_typescript_interface(engine: FrappeEngine, params: dict[str, Any]) -> ScaffoldPlan:
    doctype = str(params.get("doctype") or "").strip()
    if not doctype:
        return ScaffoldPlan(ScaffoldKind.TYPESCRIPT_INTERFACE, False, error="DocType is required.")

    merger = SchemaMerger(engine)
    root_eff = merger.get_effective_doctype(doctype, include_behavior=False)
    if root_eff is None:
        return ScaffoldPlan(
            ScaffoldKind.TYPESCRIPT_INTERFACE,
            False,
            error=f"DocType `{doctype}` not found in workspace index.",
        )

    # Collect reachable child table schemas deterministically (visited set prevents cycles)
    visited: dict[str, EffectiveDocType] = {}
    iface_names: dict[str, str] = {}

    def _collect(eff: EffectiveDocType) -> None:
        if eff.name in visited:
            return
        visited[eff.name] = eff
        iface_names[eff.name] = _ts_interface_name(eff.name)
        for fobj in eff.fields.values():
            if fobj.fieldtype in ("Table", "Table MultiSelect") and fobj.options:
                child_eff = merger.get_effective_doctype(fobj.options, include_behavior=False)
                if child_eff is not None:
                    _collect(child_eff)

    _collect(root_eff)

    # Emit child interfaces first, then root DocType interface
    blocks: list[str] = []
    for name, eff in visited.items():
        if name == root_eff.name:
            continue
        blocks.append(_render_interface_block(eff, iface_names[name], iface_names))
    blocks.append(_render_interface_block(root_eff, iface_names[root_eff.name], iface_names))

    dts_text = "\n\n".join(blocks) + "\n"
    ops: list[ScaffoldFileOp] = []
    out_path = params.get("output_path")
    if isinstance(out_path, str) and out_path.strip():
        from .security import assert_path_allowed  # pylint: disable=import-outside-toplevel

        roots = engine.allowed_roots()
        candidate = os.path.abspath(out_path.strip())
        try:
            # Verify containment via the target's nearest existing ancestor to defeat symlink escapes.
            parent_probe = os.path.dirname(candidate)
            while parent_probe and not os.path.exists(parent_probe):
                next_parent = os.path.dirname(parent_probe)
                if next_parent == parent_probe:
                    break
                parent_probe = next_parent
            assert_path_allowed(parent_probe, roots)
            assert_path_allowed(candidate, roots)
        except Exception:
            return ScaffoldPlan(
                ScaffoldKind.TYPESCRIPT_INTERFACE,
                False,
                error=f"Refusing target .d.ts path outside authorized workspace roots: {out_path}",
                preview_text=dts_text,
            )
        if os.path.exists(candidate):
            return ScaffoldPlan(
                ScaffoldKind.TYPESCRIPT_INTERFACE,
                False,
                error=f"Target .d.ts file already exists (refusing blind overwrite): {candidate}",
                preview_text=dts_text,
            )
        ops.append(
            ScaffoldFileOp(
                op_kind=ScaffoldOpKind.CREATE,
                file_path=candidate,
                new_text=dts_text,
                description=f"Write TypeScript interface for {root_eff.name}",
            )
        )

    return ScaffoldPlan(
        kind=ScaffoldKind.TYPESCRIPT_INTERFACE,
        ok=True,
        needs_confirmation=True,
        summary=f"Generate TypeScript interface for `{root_eff.name}`",
        operations=tuple(ops),
        preview_text=dts_text,
        clipboard_text=dts_text,
    )


# ---------------------------------------------------------------------------
# Fixtures Snippet Generator
# ---------------------------------------------------------------------------


def _plan_fixtures_snippet(engine: FrappeEngine, params: dict[str, Any]) -> ScaffoldPlan:
    raw_doctypes = params.get("doctypes")
    single_dt = str(params.get("doctype") or "").strip()
    doctypes: list[str] = []
    if isinstance(raw_doctypes, (list, tuple)):
        doctypes = [str(d).strip() for d in raw_doctypes if isinstance(d, str) and d.strip()]
    if not doctypes and single_dt:
        doctypes = [single_dt]
    module_filter = str(params.get("module_filter") or params.get("module") or "").strip()
    if not doctypes:
        return ScaffoldPlan(ScaffoldKind.FIXTURES_SNIPPET, False, error="At least one DocType is required.")

    builtin_custom = {"Custom Field", "Property Setter"}
    missing = [dt for dt in doctypes if dt not in builtin_custom and engine.get_doctype(dt) is None]
    if missing:
        return ScaffoldPlan(
            ScaffoldKind.FIXTURES_SNIPPET,
            False,
            error=f"DocType `{missing[0]}` not found in workspace index.",
        )

    if len(doctypes) == 1 and not isinstance(raw_doctypes, (list, tuple)):
        dt = doctypes[0]
        if module_filter:
            snippet = (
                "{\n"
                f'    "dt": {json.dumps(dt)},\n'
                f'    "filters": [["module", "=", {json.dumps(module_filter)}]],\n'
                "}\n"
            )
        else:
            snippet = f'{{\n    "dt": {json.dumps(dt)},\n}}\n'
        summary = f"Fixtures snippet for `{dt}`"
    else:
        entries: list[str] = []
        for dt in doctypes:
            if module_filter:
                entries.append(
                    f'    {{"dt": {json.dumps(dt)}, "filters": [["module", "=", {json.dumps(module_filter)}]]}},'
                )
            else:
                entries.append(f'    {{"dt": {json.dumps(dt)}}},')
        snippet = "fixtures = [\n" + "\n".join(entries) + "\n]\n"
        summary = f"Fixtures snippet for {len(doctypes)} DocType(s)"

    return ScaffoldPlan(
        kind=ScaffoldKind.FIXTURES_SNIPPET,
        ok=True,
        needs_confirmation=False,
        summary=summary,
        preview_text=snippet,
        clipboard_text=snippet,
    )


def prepare_scaffold_plan(
    engine: FrappeEngine,
    *,
    kind: ScaffoldKind | str,
    params: dict[str, Any],
) -> ScaffoldPlan:
    """Single pure read-only entrypoint for `frappe/scaffolds/prepare`."""
    try:
        resolved = ScaffoldKind(str(kind))
    except ValueError:
        return ScaffoldPlan(
            ScaffoldKind.NEW_PATCH,
            False,
            error=f"Unsupported scaffold kind `{kind}`.",
        )
    if resolved == ScaffoldKind.NEW_PATCH:
        return _plan_new_patch(engine, params)
    if resolved == ScaffoldKind.WHITELISTED_API:
        return _plan_whitelisted_api(engine, params)
    if resolved == ScaffoldKind.SCHEDULED_JOB:
        return _plan_scheduled_job(engine, params)
    if resolved == ScaffoldKind.TYPESCRIPT_INTERFACE:
        return _plan_typescript_interface(engine, params)
    return _plan_fixtures_snippet(engine, params)

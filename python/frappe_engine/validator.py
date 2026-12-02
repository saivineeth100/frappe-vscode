"""Unified deterministic validation engine for Python, JS, hooks.py, and DocType JSON."""

from __future__ import annotations

import json
import os
import pathlib
import re
from typing import TYPE_CHECKING, Literal

from .dep_inspector import DepInspector
from .hooks_evaluator import evaluate_bench_hooks, evaluate_hooks_text
from .js_analyzer import analyze_js
from .models import DiagnosticItem, MergedHooks
from .parso_analyzer import analyze_python
from .schema_merger import LIFECYCLE_METHOD_NAMES, SchemaMerger
from .security import FileTooLargeError, SensitivePathError, is_sensitive_path, normalize_path

if TYPE_CHECKING:
    from .bench_graph import FrappeEngine

STANDARD_DOC_FIELDS = frozenset(
    {
        "name",
        "owner",
        "creation",
        "modified",
        "modified_by",
        "docstatus",
        "idx",
        "_user_tags",
        "_comments",
        "_assign",
        "_liked_by",
    }
)
CHILD_DOC_FIELDS = frozenset({"parent", "parentfield", "parenttype"})
TREE_DOC_FIELDS = frozenset({"lft", "rgt", "old_parent"})

_SQL_EXPR_HINT_RE = re.compile(r"[()*]|(\s+as\s+)", re.IGNORECASE)
_TAB_PREFIX_RE = re.compile(r"^`?tab[^`]+`?\.")
_DOTTED_PATH_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$")
_FRAPPE_IGNORE_RE = re.compile(r"(?:#|//)\s*frappe-ignore:\s*([A-Za-z0-9_,\s-]+)")
_ENQUEUE_FRAMEWORK_KWARGS = frozenset(
    {
        "method",
        "queue",
        "timeout",
        "is_async",
        "now",
        "job_name",
        "job_id",
        "at_front",
        "enqueue_after_commit",
        "deduplicate",
        "on_success",
        "on_failure",
    }
)


def _major_version(version_str: str | None) -> int | None:
    if not version_str:
        return None
    m = re.match(r"^\s*v?(\d+)", version_str)
    return int(m.group(1)) if m else None


class FrappeValidator:
    """Deterministic static validator operating on live buffers, disk files, or snippets."""

    def __init__(
        self,
        engine: "FrappeEngine",
        schema_merger: SchemaMerger | None = None,
        hooks: MergedHooks | None = None,
        dep_inspector: DepInspector | None = None,
    ) -> None:
        self.engine = engine
        self.dep_inspector = dep_inspector or DepInspector(engine)
        self._hooks = hooks
        self.schema_merger = schema_merger or SchemaMerger(
            engine, hooks=hooks, dep_inspector=self.dep_inspector
        )

    def _get_hooks(self) -> MergedHooks:
        if self._hooks is None:
            self._hooks = evaluate_bench_hooks(self.engine)
        return self._hooks

    def _allowed_roots(self) -> tuple[str, ...]:
        disc = self.engine.get_snapshot().discovery
        roots = list(disc.workspace_roots)
        if disc.bench_root:
            roots.append(disc.bench_root)
        roots.extend(disc.app_paths.values())
        return tuple(dict.fromkeys(roots))

    def validate_file(self, file_path: str) -> list[DiagnosticItem]:
        """Validate a workspace file (reading live editor buffer first, gated by security.py)."""
        allowed = self._allowed_roots()
        if is_sensitive_path(file_path, allowed):
            return [
                DiagnosticItem(
                    rule_id="FRAPPE_SECURITY_DENIED",
                    severity="error",
                    file=file_path,
                    line=1,
                    col=0,
                    end_line=1,
                    end_col=0,
                    message="Access denied to protected or out-of-scope file.",
                )
            ]

        try:
            code, _ = self.engine.get_text(file_path)
        except SensitivePathError:
            return [
                DiagnosticItem(
                    rule_id="FRAPPE_SECURITY_DENIED",
                    severity="error",
                    file=file_path,
                    line=1,
                    col=0,
                    end_line=1,
                    end_col=0,
                    message="Access denied to protected or out-of-scope file.",
                )
            ]
        except (OSError, FileTooLargeError) as exc:
            return [
                DiagnosticItem(
                    rule_id="FRAPPE_IO_ERROR",
                    severity="error",
                    file=file_path,
                    line=1,
                    col=0,
                    end_line=1,
                    end_col=0,
                    message=str(exc),
                )
            ]

        lower = file_path.lower()
        if lower.endswith(".py"):
            language: Literal["python", "javascript", "json"] = "python"
        elif lower.endswith(".js"):
            language = "javascript"
        elif lower.endswith(".json"):
            language = "json"
        else:
            return []

        return self.validate_snippet(code, language, file_path=file_path)

    def validate_snippet(
        self,
        code: str,
        language: Literal["python", "javascript", "json"],
        doctype_context: str | None = None,
        file_path: str = "<snippet>",
    ) -> list[DiagnosticItem]:
        """Run deterministic rules on an inline code snippet or loaded file text."""
        diagnostics: list[DiagnosticItem] = []
        self._check_core_modification(file_path, diagnostics)

        if language == "json":
            self._validate_json(code, file_path, diagnostics)
            return self._filter_ignored(code, diagnostics)
        if language == "javascript":
            self._validate_js(code, file_path, doctype_context, diagnostics)
            return self._filter_ignored(code, diagnostics)

        self._validate_python(code, file_path, doctype_context, diagnostics)
        if os.path.basename(file_path).lower() == "hooks.py":
            self._validate_hooks_py(code, file_path, diagnostics)
        return self._filter_ignored(code, diagnostics)

    @staticmethod
    def _filter_ignored(
        code: str, diagnostics: list[DiagnosticItem]
    ) -> list[DiagnosticItem]:
        if not diagnostics:
            return diagnostics
        ignored_by_line: dict[int, set[str]] = {}
        for idx, line in enumerate(code.splitlines(), start=1):
            m = _FRAPPE_IGNORE_RE.search(line)
            if not m:
                continue
            codes = {
                tok.strip().upper()
                for tok in m.group(1).split(",")
                if tok.strip()
            }
            if codes:
                ignored_by_line.setdefault(idx, set()).update(codes)
                # Also allow comment directly above a statement line
                if line.lstrip().startswith(("#", "//")):
                    ignored_by_line.setdefault(idx + 1, set()).update(codes)
        if not ignored_by_line:
            return diagnostics
        filtered: list[DiagnosticItem] = []
        for d in diagnostics:
            if d.rule_id in ("FRAPPE_SECURITY_DENIED", "FRAPPE_SYNTAX"):
                filtered.append(d)
                continue
            line_codes = ignored_by_line.get(d.line)
            if line_codes and d.rule_id.upper() in line_codes:
                continue
            filtered.append(d)
        return filtered

    def _check_core_modification(
        self, file_path: str, diagnostics: list[DiagnosticItem]
    ) -> None:
        if file_path.startswith("<"):
            return
        snap = self.engine.get_snapshot()
        custom_apps = [a for a in snap.discovery.app_order if a not in ("frappe", "erpnext", "hrms")]
        if not custom_apps:
            return
        norm = normalize_path(file_path).replace("\\", "/")
        for core in ("frappe", "erpnext"):
            core_path = snap.discovery.app_paths.get(core)
            if core_path:
                norm_core = core_path.replace("\\", "/").rstrip("/") + "/"
                if norm.startswith(norm_core):
                    diagnostics.append(
                        DiagnosticItem(
                            rule_id="FRAPPE_CORE_MODIFICATION",
                            severity="warning",
                            file=file_path,
                            line=1,
                            col=0,
                            end_line=1,
                            end_col=0,
                            message=(
                                f"Editing core app '{core}' directly when custom app(s) "
                                f"({', '.join(custom_apps)}) exist risks losing changes on bench update."
                            ),
                            suggested_fix="Extend via Custom Fields, doc_events, or override_doctype_class in your custom app.",
                        )
                    )
                    return

    def _validate_json(
        self, code: str, file_path: str, diagnostics: list[DiagnosticItem]
    ) -> None:
        try:
            json.loads(code)
        except json.JSONDecodeError as err:
            diagnostics.append(
                DiagnosticItem(
                    rule_id="FRAPPE_SYNTAX",
                    severity="error",
                    file=file_path,
                    line=err.lineno,
                    col=max(0, err.colno - 1),
                    end_line=err.lineno,
                    end_col=max(0, err.colno),
                    message=f"Invalid JSON: {err.msg}",
                )
            )

    def _validate_js(
        self,
        code: str,
        file_path: str,
        doctype_context: str | None,
        diagnostics: list[DiagnosticItem],
    ) -> None:
        _ = doctype_context
        analysis = analyze_js(code, file_path=file_path)
        for err in analysis.syntax_errors:
            diagnostics.append(
                DiagnosticItem(
                    rule_id="FRAPPE_SYNTAX",
                    severity="error",
                    file=file_path,
                    line=err.line,
                    col=err.col,
                    end_line=err.end_line,
                    end_col=err.end_col,
                    message=err.message,
                )
            )

        snap = self.engine.get_snapshot()
        has_doctypes = bool(snap.doctypes)
        for reg in analysis.form_handlers:
            if has_doctypes and self.engine.get_doctype(reg.doctype) is None:
                diagnostics.append(
                    DiagnosticItem(
                        rule_id="FRAPPE_UNKNOWN_DOCTYPE",
                        severity="error",
                        file=file_path,
                        line=reg.line,
                        col=reg.col,
                        end_line=reg.end_line,
                        end_col=reg.end_col,
                        message=f"DocType '{reg.doctype}' was not found in the indexed bench.",
                    )
                )

        frappe_ver = _major_version(snap.discovery.app_versions.get("frappe"))
        if frappe_ver is None or frappe_ver >= 14:
            for line, col in analysis.cur_frm_usages:
                diagnostics.append(
                    DiagnosticItem(
                        rule_id="FRAPPE_DEPRECATED_CUR_FRM",
                        severity="warning",
                        file=file_path,
                        line=line,
                        col=col,
                        end_line=line,
                        end_col=col + len("cur_frm"),
                        message="`cur_frm` is deprecated in modern Frappe; use the `frm` argument passed to `frappe.ui.form.on` handlers.",
                        suggested_fix="Replace `cur_frm` with `frm`.",
                    )
                )

        for call in analysis.calls:
            if call.callee in ("frappe.call", "frm.call") and call.callable_arg:
                self._validate_callable_call(
                    call, file_path, diagnostics, require_whitelist=True
                )

    def _validate_callable_call(
        self,
        call: Any,
        file_path: str,
        diagnostics: list[DiagnosticItem],
        *,
        require_whitelist: bool,
    ) -> None:
        if not call.callable_arg or not _DOTTED_PATH_RE.match(call.callable_arg):
            return
        snap = self.engine.get_snapshot()
        root_app = call.callable_arg.split(".", 1)[0]
        resolved = self.dep_inspector.resolve_symbol(call.callable_arg)
        if not resolved.get("found"):
            if root_app in snap.apps:
                diagnostics.append(
                    DiagnosticItem(
                        rule_id="FRAPPE_UNKNOWN_CALLABLE",
                        severity="warning",
                        file=file_path,
                        line=call.line,
                        col=call.col,
                        end_line=call.end_line,
                        end_col=call.end_col,
                        message=f"Callable target `{call.callable_arg}` was not found in indexed app `{root_app}`.",
                        suggested_fix="Verify module path and function name.",
                    )
                )
            return

        if resolved.get("kind") not in ("function", "method"):
            return

        if require_whitelist and not resolved.get("is_whitelisted"):
            diagnostics.append(
                DiagnosticItem(
                    rule_id="FRAPPE_NOT_WHITELISTED",
                    severity="warning",
                    file=file_path,
                    line=call.line,
                    col=call.col,
                    end_line=call.end_line,
                    end_col=call.end_col,
                    message=f"Endpoint `{call.callable_arg}` is not decorated with `@frappe.whitelist()`.",
                    suggested_fix="Add `@frappe.whitelist()` to the target function.",
                )
            )

        if call.is_incomplete or call.positional_count > 1:
            return
        params = resolved.get("params") or []
        if any(p.get("kind") in ("vararg", "kwarg") for p in params):
            return
        required = [
            p["name"]
            for p in params
            if p.get("default") is None
            and p.get("kind") == "positional"
            and p.get("name") not in ("self", "cls")
        ]
        if not required:
            return
        passed = set(call.passed_kwarg_names) - (
            _ENQUEUE_FRAMEWORK_KWARGS if call.callee == "frappe.enqueue" else set()
        )
        missing = [name for name in required if name not in passed]
        if missing:
            diagnostics.append(
                DiagnosticItem(
                    rule_id="FRAPPE_MISSING_REQUIRED_ARG",
                    severity="warning",
                    file=file_path,
                    line=call.line,
                    col=call.col,
                    end_line=call.end_line,
                    end_col=call.end_col,
                    message=(
                        f"Call to `{call.callable_arg}` is missing required parameter(s): "
                        + ", ".join(f"`{m}`" for m in missing)
                    ),
                    suggested_fix=f"Pass {', '.join(missing)} in arguments.",
                )
            )

    def _is_field_valid_for_doctype(self, dt_name: str, field_expr: str) -> bool:
        raw = field_expr.strip()
        if not raw or _SQL_EXPR_HINT_RE.search(raw):
            return True
        cleaned = _TAB_PREFIX_RE.sub("", raw).strip()
        if not cleaned:
            return True

        eff = self.schema_merger.get_effective_doctype(dt_name)
        if eff is None:
            return True

        if "." in cleaned:
            child_field, child_col = cleaned.split(".", 1)
            child_eff = eff.child_tables.get(child_field)
            if child_eff is not None:
                return (
                    child_col in child_eff.fields
                    or child_col in STANDARD_DOC_FIELDS
                    or child_col in CHILD_DOC_FIELDS
                )
            return True

        if cleaned in eff.fields or cleaned in STANDARD_DOC_FIELDS:
            return True
        if eff.istable and cleaned in CHILD_DOC_FIELDS:
            return True
        if eff.is_tree and cleaned in TREE_DOC_FIELDS:
            return True
        return False

    def _validate_python(
        self,
        code: str,
        file_path: str,
        doctype_context: str | None,
        diagnostics: list[DiagnosticItem],
    ) -> None:
        snap = self.engine.get_snapshot()
        analysis = analyze_python(
            code, file_path=file_path, py_version=snap.discovery.python_version
        )
        for err in analysis.syntax_errors:
            diagnostics.append(
                DiagnosticItem(
                    rule_id="FRAPPE_SYNTAX",
                    severity="error",
                    file=file_path,
                    line=err.line,
                    col=err.col,
                    end_line=err.end_line,
                    end_col=err.end_col,
                    message=err.message,
                )
            )

        has_doctypes = bool(snap.doctypes)
        for call in analysis.frappe_calls:
            if call.callee == "frappe.db.sql" and call.sql_arg_is_unsafe:
                diagnostics.append(
                    DiagnosticItem(
                        rule_id="FRAPPE_UNSAFE_SQL",
                        severity="warning",
                        file=file_path,
                        line=call.line,
                        col=call.col,
                        end_line=call.end_line,
                        end_col=call.end_col,
                        message="Avoid string interpolation/concatenation inside `frappe.db.sql`; use parameterized `%s` or `%(name)s` placeholders or `frappe.qb`.",
                        suggested_fix="Pass query parameters as the second argument or rewrite using `frappe.qb`.",
                    )
                )

            if call.callable_arg and _DOTTED_PATH_RE.match(call.callable_arg):
                self._validate_callable_call(
                    call,
                    file_path,
                    diagnostics,
                    require_whitelist=(call.callee == "frappe.call"),
                )
                continue

            if call.callee == "frappe.get_doc" and call.in_loop and not call.is_dict_doc:
                diagnostics.append(
                    DiagnosticItem(
                        rule_id="FRAPPE_N_PLUS_ONE",
                        severity="warning",
                        file=file_path,
                        line=call.line,
                        col=call.col,
                        end_line=call.end_line,
                        end_col=call.end_col,
                        message="Avoid calling `frappe.get_doc()` inside a loop (N+1 query risk).",
                        suggested_fix="Batch-fetch records before the loop with `frappe.get_all()` or `frappe.qb`.",
                    )
                )

            target_dt = call.doctype_arg or doctype_context
            if call.doctype_arg and not call.doctype_is_dynamic and has_doctypes:
                if self.engine.get_doctype(call.doctype_arg) is None:
                    diagnostics.append(
                        DiagnosticItem(
                            rule_id="FRAPPE_UNKNOWN_DOCTYPE",
                            severity="error",
                            file=file_path,
                            line=call.line,
                            col=call.col,
                            end_line=call.end_line,
                            end_col=call.end_col,
                            message=f"DocType '{call.doctype_arg}' was not found in the indexed bench.",
                        )
                    )
                    continue

            if target_dt and has_doctypes and self.engine.get_doctype(target_dt) is not None:
                for field_arg in call.field_args:
                    if not self._is_field_valid_for_doctype(target_dt, field_arg):
                        diagnostics.append(
                            DiagnosticItem(
                                rule_id="FRAPPE_UNKNOWN_FIELD",
                                severity="error",
                                file=file_path,
                                line=call.line,
                                col=call.col,
                                end_line=call.end_line,
                                end_col=call.end_col,
                                message=f"Field '{field_arg}' does not exist on effective DocType '{target_dt}'.",
                            )
                        )
            for dt_override, field_arg in call.filter_field_targets:
                if dt_override is None:
                    continue
                if has_doctypes and self.engine.get_doctype(dt_override) is not None:
                    if not self._is_field_valid_for_doctype(dt_override, field_arg):
                        diagnostics.append(
                            DiagnosticItem(
                                rule_id="FRAPPE_UNKNOWN_FIELD",
                                severity="error",
                                file=file_path,
                                line=call.line,
                                col=call.col,
                                end_line=call.end_line,
                                end_col=call.end_col,
                                message=f"Field '{field_arg}' does not exist on effective DocType '{dt_override}'.",
                            )
                        )

        # Check frappe.db.commit() inside Document lifecycle methods or doc_events hooks
        doc_event_targets: set[str] = set()
        hooks = self._get_hooks()
        for ev_map in hooks.doc_events.values():
            for entries in ev_map.values():
                for entry in entries:
                    doc_event_targets.add(entry.target)

        mod_dotted_prefix = self._infer_dotted_module(file_path)
        for cls in analysis.classes:
            is_doc_subclass = any("Document" in b or "Controller" in b for b in cls.bases)
            for fn in cls.methods:
                if not fn.calls_db_commit:
                    continue
                is_lifecycle = is_doc_subclass and fn.name in LIFECYCLE_METHOD_NAMES
                is_hooked = bool(
                    mod_dotted_prefix and f"{mod_dotted_prefix}.{cls.name}.{fn.name}" in doc_event_targets
                )
                if is_lifecycle or is_hooked:
                    for commit_line in fn.calls_db_commit:
                        diagnostics.append(
                            DiagnosticItem(
                                rule_id="FRAPPE_COMMIT_IN_HOOK",
                                severity="error",
                                file=file_path,
                                line=commit_line,
                                col=0,
                                end_line=commit_line,
                                end_col=80,
                                message=(
                                    f"Do not call `frappe.db.commit()` inside lifecycle hook `{fn.name}()`; "
                                    "Frappe manages the request/job transaction boundary."
                                ),
                                suggested_fix="Remove `frappe.db.commit()` and let Frappe commit or rollback atomically.",
                            )
                        )

        for fn in analysis.functions:
            if not fn.calls_db_commit:
                continue
            if mod_dotted_prefix and f"{mod_dotted_prefix}.{fn.name}" in doc_event_targets:
                for commit_line in fn.calls_db_commit:
                    diagnostics.append(
                        DiagnosticItem(
                            rule_id="FRAPPE_COMMIT_IN_HOOK",
                            severity="error",
                            file=file_path,
                            line=commit_line,
                            col=0,
                            end_line=commit_line,
                            end_col=80,
                            message=(
                                f"Do not call `frappe.db.commit()` inside `doc_events` hook `{fn.name}()`."
                            ),
                            suggested_fix="Remove `frappe.db.commit()` from the doc_event handler.",
                        )
                    )

        self._check_unregistered_patch(file_path, analysis, diagnostics)

    def _check_unregistered_patch(
        self, file_path: str, analysis: Any, diagnostics: list[DiagnosticItem]
    ) -> None:
        if file_path.startswith("<"):
            return
        if os.path.basename(file_path) == "__init__.py":
            return
        exec_fn = next((fn for fn in analysis.functions if fn.name == "execute"), None)
        if exec_fn is None:
            return
        norm = pathlib.Path(normalize_path(file_path))
        snap = self.engine.get_snapshot()
        for app_name, app_path in snap.discovery.app_paths.items():
            if app_name in ("frappe", "erpnext", "hrms"):
                continue
            app_pkg = pathlib.Path(normalize_path(app_path)) / app_name
            try:
                rel = norm.relative_to(app_pkg)
            except ValueError:
                continue
            if not rel.parts or rel.parts[0] != "patches":
                continue
            dotted = ".".join([app_name, *rel.parts[:-1], pathlib.Path(rel.parts[-1]).stem])
            registered = self.engine.parse_patches_txt(app_name)
            if dotted not in registered and f"execute:{dotted}" not in registered:
                diagnostics.append(
                    DiagnosticItem(
                        rule_id="FRAPPE_UNREGISTERED_PATCH",
                        severity="warning",
                        file=file_path,
                        line=exec_fn.line,
                        col=exec_fn.col,
                        end_line=exec_fn.line,
                        end_col=exec_fn.col + len("def execute"),
                        message=f"Patch `{dotted}` is not registered in `{app_name}/patches.txt`.",
                        suggested_fix=f"Add `{dotted}` under `[post_model_sync]` in `{app_name}/patches.txt`.",
                    )
                )
            return

    def _infer_dotted_module(self, file_path: str) -> str | None:
        if file_path.startswith("<"):
            return None
        norm = pathlib.Path(normalize_path(file_path))
        snap = self.engine.get_snapshot()
        for app_name, app_path in snap.discovery.app_paths.items():
            app_root = pathlib.Path(app_path)
            try:
                rel = norm.relative_to(app_root)
            except ValueError:
                continue
            parts = list(rel.parts)
            if not parts:
                return None
            if parts[-1] == "__init__.py":
                parts = parts[:-1]
            else:
                parts[-1] = pathlib.Path(parts[-1]).stem
            return ".".join(parts)
        return None

    def _validate_hooks_py(
        self, code: str, file_path: str, diagnostics: list[DiagnosticItem]
    ) -> None:
        snap = self.engine.get_snapshot()
        app_name = "custom_app"
        app_version = None
        norm = normalize_path(file_path)
        for cand_name, cand_path in snap.discovery.app_paths.items():
            try:
                if os.path.commonpath([norm, cand_path]) == cand_path:
                    app_name = cand_name
                    app_version = snap.discovery.app_versions.get(cand_name)
                    break
            except ValueError:
                continue

        hooks_dict, opaques = evaluate_hooks_text(
            code,
            app_name=app_name,
            file_path=file_path,
            app_version=app_version,
            py_version=snap.discovery.python_version,
        )

        lines = code.splitlines()

        def _line_for(target: str) -> int:
            for idx, ln in enumerate(lines, start=1):
                if ln.lstrip().startswith("#"):
                    continue
                if target in ln:
                    return idx
            return 1

        has_doctypes = bool(snap.doctypes)
        doctype_key_severity: Literal["error", "info"] | None = None
        if has_doctypes:
            if snap.discovery.mode == "bench":
                doctype_key_severity = "error"
            elif "frappe" in snap.apps and "erpnext" in snap.apps:
                doctype_key_severity = "error"
            else:
                doctype_key_severity = "info"

        hook_doctypes: list[str] = []
        dotted_targets: list[str] = []
        doc_events = hooks_dict.get("doc_events")
        if isinstance(doc_events, dict):
            for dt_key, ev_map in doc_events.items():
                if isinstance(dt_key, str) and dt_key != "*":
                    hook_doctypes.append(dt_key)
                if isinstance(ev_map, dict):
                    for val in ev_map.values():
                        if isinstance(val, str):
                            dotted_targets.append(val)
                        elif isinstance(val, list):
                            dotted_targets.extend(v for v in val if isinstance(v, str))

        for key in ("override_doctype_class", "override_whitelisted_methods"):
            mapping = hooks_dict.get(key)
            if isinstance(mapping, dict):
                if key == "override_doctype_class":
                    hook_doctypes.extend(k for k in mapping.keys() if isinstance(k, str) and k != "*")
                dotted_targets.extend(v for v in mapping.values() if isinstance(v, str))

        for key in ("permission_query_conditions", "has_permission"):
            mapping = hooks_dict.get(key)
            if isinstance(mapping, dict):
                hook_doctypes.extend(k for k in mapping.keys() if isinstance(k, str) and k != "*")
                dotted_targets.extend(v for v in mapping.values() if isinstance(v, str))

        for key in ("doctype_js", "doctype_list_js", "doctype_tree_js", "doctype_calendar_js"):
            mapping = hooks_dict.get(key)
            if isinstance(mapping, dict):
                hook_doctypes.extend(k for k in mapping.keys() if isinstance(k, str) and k != "*")

        sched = hooks_dict.get("scheduler_events")
        if isinstance(sched, dict):
            for val in sched.values():
                if isinstance(val, list):
                    dotted_targets.extend(v for v in val if isinstance(v, str))
                elif isinstance(val, dict):
                    for sub in val.values():
                        if isinstance(sub, list):
                            dotted_targets.extend(v for v in sub if isinstance(v, str))

        if doctype_key_severity is not None:
            for dt_key in dict.fromkeys(hook_doctypes):
                if self.engine.get_doctype(dt_key) is None:
                    ln = _line_for(dt_key)
                    diagnostics.append(
                        DiagnosticItem(
                            rule_id="FRAPPE_UNKNOWN_DOCTYPE",
                            severity=doctype_key_severity,
                            file=file_path,
                            line=ln,
                            col=0,
                            end_line=ln,
                            end_col=len(lines[ln - 1]) if 0 <= ln - 1 < len(lines) else 80,
                            message=f"DocType '{dt_key}' referenced in hooks.py was not found in the indexed bench.",
                        )
                    )

        for target in dict.fromkeys(dotted_targets):
            if not _DOTTED_PATH_RE.match(target):
                continue
            res = self.dep_inspector.resolve_symbol(target)
            if not res.get("found"):
                ln = _line_for(target)
                diagnostics.append(
                    DiagnosticItem(
                        rule_id="FRAPPE_BROKEN_HOOK",
                        severity="error",
                        file=file_path,
                        line=ln,
                        col=0,
                        end_line=ln,
                        end_col=len(lines[ln - 1]) if 0 <= ln - 1 < len(lines) else 80,
                        message=f"Hook target `{target}` could not be resolved in the bench.",
                        suggested_fix="Verify module path and symbol spelling.",
                    )
                )

        for opq in opaques:
            diagnostics.append(
                DiagnosticItem(
                    rule_id="FRAPPE_OPAQUE_HOOK",
                    severity="info",
                    file=file_path,
                    line=opq.line,
                    col=0,
                    end_line=opq.line,
                    end_col=80,
                    message=f"Dynamic `{opq.hook_name}` expression cannot be statically verified: `{opq.raw_expr}`.",
                )
            )

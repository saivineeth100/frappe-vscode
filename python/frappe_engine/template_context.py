"""Static Jinja & Embedded Template Context Service (C13: F042, F043, F044).

Pure static lexical analysis of Frappe Print Format and Web View Jinja templates:
- Zero template rendering, zero workspace imports, zero live site queries.
- Resolves Print Format DocType bindings strictly from authorized sibling metadata.
- Provides version-qualified Frappe Jinja safe namespace globals & `hooks.py` filters/methods.
- Tracks `{% set %}` aliases/shadowing and nested `{% for row in doc.items %}` child-table
  loops with proper inner shadowing, outer restoration, and `{% else %}` / post-loop isolation.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import json
import os
import re
from typing import Any

from lsprotocol import types as lsp

from .bench_graph import FrappeEngine
from .registry import LAYOUT_FIELD_TYPES
from .schema_merger import SchemaMerger
from .security import SensitivePathError, assert_path_allowed, safe_read_text
from .spans import SourceMap

# Qualified Frappe Jinja safe namespace (NOT the full Python API surface)
_FRAPPE_JINJA_EXPORTS: dict[str, tuple[str, str]] = {
    "frappe._": ("_(msg, lang=None, context=None)", "Translate string in template"),
    "frappe.format": ("format(value, df=None, doc=None)", "Format value according to DocField metadata"),
    "frappe.format_value": ("format_value(value, df=None, doc=None)", "Format value for display"),
    "frappe.format_date": ("format_date(string_date, format_string=None)", "Format date string"),
    "frappe.get_doc": ("get_doc(doctype, name=None)", "Load document in Jinja safe namespace"),
    "frappe.get_all": ("get_all(doctype, filters=None, fields=None)", "Query records in Jinja safe namespace"),
    "frappe.get_list": ("get_list(doctype, filters=None, fields=None)", "Permission-filtered query in Jinja"),
    "frappe.get_meta": ("get_meta(doctype)", "Get DocType metadata"),
    "frappe.get_url": ("get_url(uri=None)", "Build full site URL"),
    "frappe.render_template": ("render_template(template, context)", "Render nested Jinja template"),
    "frappe.db.get_value": ("db.get_value(doctype, filters, fieldname)", "Read field value in Jinja"),
    "frappe.db.get_single_value": ("db.get_single_value(doctype, fieldname)", "Read Single DocType value"),
    "frappe.utils.fmt_money": ("utils.fmt_money(amount, precision=None, currency=None)", "Format currency amount"),
    "frappe.utils.formatdate": ("utils.formatdate(string_date, format_string=None)", "Format date"),
    "frappe.utils.nowdate": ("utils.nowdate()", "Current site date string"),
    "frappe.utils.flt": ("utils.flt(val, precision=None)", "Convert to float"),
    "frappe.utils.cint": ("utils.cint(val)", "Convert to integer"),
    "frappe.utils.money_in_words": ("utils.money_in_words(number, main_currency=None)", "Amount in words"),
}

_BUILTIN_JINJA_FILTERS: tuple[tuple[str, str], ...] = (
    ("abs", "Absolute value"),
    ("default", "Fallback value if undefined"),
    ("escape", "HTML-escape string"),
    ("first", "First item of sequence"),
    ("float", "Convert to float"),
    ("int", "Convert to int"),
    ("join", "Join sequence with separator"),
    ("last", "Last item of sequence"),
    ("length", "Length of sequence or mapping"),
    ("lower", "Lowercase string"),
    ("round", "Round numeric value"),
    ("safe", "Mark string as safe HTML"),
    ("sort", "Sort iterable"),
    ("title", "Title-case string"),
    ("trim", "Strip leading/trailing whitespace"),
    ("upper", "Uppercase string"),
)

_TOKEN_RE = re.compile(
    r"(\{\#.*?\#\}|\{\%-?\s*raw\s*-?\%\}.*?\{\%-?\s*endraw\s*-?\%\}|\{\%.*?\%\}|\{\{.*?\}\})",
    re.DOTALL,
)
_FOR_RE = re.compile(
    r"^\{\%-?\s*for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\s*(?:-?\%\})?$",
    re.DOTALL,
)
_ELSE_RE = re.compile(r"^\{\%-?\s*else\s*-?\%\}$")
_ENDFOR_RE = re.compile(r"^\{\%-?\s*endfor\s*-?\%\}$")
_SET_RE = re.compile(
    r"^\{\%-?\s*set\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+?)\s*-?\%\}$",
    re.DOTALL,
)
_FRAPPE_ATTR_RE = re.compile(r"(?:^|[^A-Za-z0-9_])(frappe(?:\.[a-z_][a-z0-9_]*)*)\.([A-Za-z0-9_]*)$")
_VAR_ATTR_RE = re.compile(r"(?:^|[^A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z0-9_]*)$")
_GET_FORMATTED_RE = re.compile(
    r"(?:^|[^A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\.get_formatted\(\s*([\"'])([A-Za-z0-9_]*)$"
)
_FILTER_PIPE_RE = re.compile(r"\|\s*([A-Za-z0-9_]*)$")
_TABLE_TYPES = frozenset({"Table", "Table MultiSelect"})


@dataclass(frozen=True, slots=True)
class HookJinjaContribution:
    name: str
    dotted_path: str
    kind: str  # "method" | "filter"
    app_name: str


_MACRO_RE = re.compile(
    r"^\{\%-?\s*macro\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*-?\%\}$",
    re.DOTALL,
)
_INCLUDE_EXTENDS_RE = re.compile(
    r"^\{\%-?\s*(?:include|extends)\s+(['\"])([^'\"]+)\1\s*.*-?\%\}$",
    re.DOTALL,
)
_BARE_IDENT_RE = re.compile(r"(?:^|[\s(,\[+\-*/=])([A-Za-z_][A-Za-z0-9_]*|)$")


def _resolve_print_format_doctype(
    html_path: str, authorized_roots: tuple[str, ...]
) -> str | None:
    """Resolve proven DocType from sibling Print Format or Web Form/Web View JSON metadata (never filename)."""
    if not html_path:
        return None
    base, _ = os.path.splitext(html_path)
    sibling_json = base + ".json"
    if not os.path.isfile(sibling_json):
        return None
    try:
        text = safe_read_text(sibling_json, authorized_roots)
        data = json.loads(text)
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    kind = data.get("doctype")
    if kind in ("Print Format", "Web Form", "Web Template", "Email Template"):
        for key in ("doc_type", "reference_doctype"):
            dt = data.get(key)
            if isinstance(dt, str) and dt.strip():
                return dt.strip()
    elif kind == "DocType":
        name = data.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()
    return None


def _collect_hooks_jinja_contributions(
    engine: FrappeEngine, authorized_roots: tuple[str, ...]
) -> tuple[HookJinjaContribution, ...]:
    """Statically parse literal `jinja = {"methods": [...], "filters": [...]}` from app hooks.py."""
    snap = engine.get_snapshot()
    contributions: list[HookJinjaContribution] = []
    for app_name, app_root in snap.discovery.app_paths.items():
        hooks_path = os.path.join(app_root, app_name, "hooks.py")
        if not os.path.isfile(hooks_path):
            continue
        try:
            text = safe_read_text(hooks_path, authorized_roots)
            tree = ast.parse(text, filename=hooks_path)
        except Exception:
            continue
        for node in tree.body:
            if not isinstance(node, ast.Assign):
                continue
            if not any(isinstance(t, ast.Name) and t.id == "jinja" for t in node.targets):
                continue
            try:
                val = ast.literal_eval(node.value)
            except Exception:
                continue
            if not isinstance(val, dict):
                continue
            for key, kind in (("methods", "method"), ("filters", "filter")):
                raw_items = val.get(key)
                if isinstance(raw_items, str):
                    raw_items = [raw_items]
                if not isinstance(raw_items, (list, tuple)):
                    continue
                for entry in raw_items:
                    if isinstance(entry, str) and entry.strip():
                        dotted = entry.strip()
                        short_name = dotted.rsplit(".", 1)[-1]
                        contributions.append(
                            HookJinjaContribution(
                                name=short_name,
                                dotted_path=dotted,
                                kind=kind,
                                app_name=app_name,
                            )
                        )
    return tuple(contributions)


def _active_jinja_block(source: str, cursor_offset: int) -> tuple[str, int, str] | None:
    """Return `(kind, content_start, prefix_before_cursor)` if cursor is inside `{{ ... }}` or `{% ... %}`.

    Returns `None` inside plain HTML, `{# ... #}` comments, or `{% raw %}...{% endraw %}` blocks.
    """
    for m in _TOKEN_RE.finditer(source):
        start, end = m.start(), m.end()
        if end < cursor_offset:
            continue
        if start > cursor_offset:
            break
        tok = m.group(0)
        if tok.startswith("{#") or tok.lower().startswith("{% raw") or tok.lower().startswith("{%- raw"):
            return None
        if tok.startswith("{{") and cursor_offset >= start + 2:
            return ("expr", start + 2, source[start + 2 : cursor_offset])
        if tok.startswith("{%") and cursor_offset >= start + 2:
            return ("stmt", start + 2, source[start + 2 : cursor_offset])
        return None
    # Tolerant handling for unclosed `{{ ...` or `{% ...` before cursor
    before = source[:cursor_offset]
    last_open_expr = before.rfind("{{")
    last_close_expr = before.rfind("}}")
    if last_open_expr > last_close_expr:
        # Ensure we are not inside an unclosed comment `{#`
        if before.rfind("{#") <= last_open_expr:
            return ("expr", last_open_expr + 2, before[last_open_expr + 2 :])
    return None


class JinjaTemplateContextService:
    """C13 static Jinja template context, completion, and hover service."""

    def __init__(self, engine: FrappeEngine) -> None:
        self._engine = engine
        self._merger = SchemaMerger(engine)

    def _authorized_roots(self) -> tuple[str, ...]:
        snap = self._engine.get_snapshot()
        roots: list[str] = []
        if snap.discovery.bench_root:
            roots.append(snap.discovery.bench_root)
        roots.extend(snap.discovery.app_paths.values())
        return tuple(dict.fromkeys(r for r in roots if r))

    def _resolve_child_doctype(self, parent_doctype: str, table_field: str) -> str | None:
        eff = self._merger.get_effective_doctype(parent_doctype, include_behavior=False)
        if eff is None:
            return None
        fobj = eff.fields.get(table_field)
        if fobj is None or fobj.fieldtype not in _TABLE_TYPES or not fobj.options:
            return None
        if self._engine.get_doctype(fobj.options) is None:
            return None
        return fobj.options

    def _collect_static_macros(
        self,
        source: str,
        file_path: str,
        roots: tuple[str, ...],
        *,
        depth: int = 0,
        visited: set[str] | None = None,
    ) -> dict[str, str]:
        """Collect static `{% macro name(params) %}` definitions including single-hop `include`/`extends`."""
        macros: dict[str, str] = {}
        seen = visited if visited is not None else set()
        if file_path:
            seen.add(os.path.realpath(file_path))
        snap = self._engine.get_snapshot()
        for m in _TOKEN_RE.finditer(source):
            tok = m.group(0)
            if not tok.startswith("{%"):
                continue
            mm = _MACRO_RE.match(tok)
            if mm:
                macros[mm.group(1)] = f"macro {mm.group(1)}({mm.group(2).strip()})"
                continue
            if depth < 2:
                inc_m = _INCLUDE_EXTENDS_RE.match(tok)
                if inc_m:
                    rel_tpl = inc_m.group(2).lstrip("/")
                    for app_name, app_root in snap.discovery.app_paths.items():
                        cand = os.path.join(app_root, app_name, rel_tpl)
                        try:
                            resolved_cand = assert_path_allowed(cand, roots)
                        except (OSError, ValueError, SensitivePathError):
                            continue
                        if os.path.isfile(resolved_cand):
                            if resolved_cand in seen:
                                break
                            try:
                                inc_src = safe_read_text(resolved_cand, roots)
                            except (OSError, ValueError, SensitivePathError):
                                break
                            macros.update(
                                self._collect_static_macros(
                                    inc_src,
                                    resolved_cand,
                                    roots,
                                    depth=depth + 1,
                                    visited=seen,
                                )
                            )
                            break
        return macros

    def resolve_lexical_bindings(
        self,
        source: str,
        cursor_offset: int,
        *,
        root_doctype: str | None,
    ) -> dict[str, str | None]:
        """Compute lexical variable -> proven DocType bindings active at *cursor_offset*."""
        # Each frame is a dict of bindings introduced in that scope; None means explicitly shadowed/unknown
        frames: list[dict[str, str | None]] = [{}]
        if root_doctype and self._engine.get_doctype(root_doctype) is not None:
            frames[0]["doc"] = root_doctype

        def _lookup(var_name: str) -> str | None:
            for frame in reversed(frames):
                if var_name in frame:
                    return frame[var_name]
            return None

        # Stack tracking loop frames so `{% else %}` clears the loop variable without popping the frame
        loop_vars: list[str | None] = []

        for m in _TOKEN_RE.finditer(source):
            if m.start() >= cursor_offset:
                break
            tok = m.group(0)
            if not tok.startswith("{%"):
                continue

            for_m = _FOR_RE.match(tok)
            if for_m:
                loop_var, owner_var, table_field = for_m.group(1), for_m.group(2), for_m.group(3)
                owner_dt = _lookup(owner_var)
                child_dt = self._resolve_child_doctype(owner_dt, table_field) if owner_dt else None
                frames.append({loop_var: child_dt})
                loop_vars.append(loop_var)
                continue

            if _ELSE_RE.match(tok):
                if loop_vars and len(frames) > 1:
                    lvar = loop_vars[-1]
                    # Inside {% else %}, no row value is assumed; shadow loop var as None
                    if lvar is not None:
                        frames[-1][lvar] = None
                continue

            if _ENDFOR_RE.match(tok):
                if len(frames) > 1:
                    frames.pop()
                if loop_vars:
                    loop_vars.pop()
                continue

            set_m = _SET_RE.match(tok)
            if set_m:
                lhs, rhs = set_m.group(1), set_m.group(2).strip()
                if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", rhs):
                    frames[-1][lhs] = _lookup(rhs)
                else:
                    # Shadowing with scalar/expression drops any prior schema binding
                    frames[-1][lhs] = None

        resolved: dict[str, str | None] = {}
        for frame in frames:
            resolved.update(frame)
        return resolved

    def hover(
        self,
        source: str,
        *,
        file_path: str,
        position: lsp.Position,
        explicit_doctype: str | None = None,
    ) -> lsp.Hover | None:
        """Provide static hover metadata inside Jinja `{{ ... }}` / `{% ... %}` expressions."""
        smap = SourceMap(source)
        cursor_offset = smap.from_position(position.line, position.character)
        if _active_jinja_block(source, cursor_offset) is None:
            return None

        # Extract dotted identifier around cursor
        start = cursor_offset
        while start > 0 and (source[start - 1].isalnum() or source[start - 1] in "._"):
            start -= 1
        end = cursor_offset
        while end < len(source) and (source[end].isalnum() or source[end] in "._"):
            end += 1
        expr = source[start:end].strip(".")
        if not expr:
            return None

        roots = self._authorized_roots()
        root_dt = explicit_doctype or _resolve_print_format_doctype(file_path, roots)

        # 1. Frappe Jinja safe namespace hover
        if expr in _FRAPPE_JINJA_EXPORTS:
            sig, doc = _FRAPPE_JINJA_EXPORTS[expr]
            return lsp.Hover(
                contents=lsp.MarkupContent(
                    kind=lsp.MarkupKind.Markdown,
                    value=f"```python\nfrappe.{sig}\n```\n\n{doc}",
                )
            )

        # 2. Bound DocType field hover (`doc.field` / `row.field`)
        if "." in expr:
            var_name, field_name = expr.split(".", 1)
            if "." not in field_name:
                bindings = self.resolve_lexical_bindings(source, cursor_offset, root_doctype=root_dt)
                bound_dt = bindings.get(var_name)
                if bound_dt:
                    eff = self._merger.get_effective_doctype(bound_dt, include_behavior=False)
                    fobj = eff.fields.get(field_name) if eff is not None else None
                    if fobj is not None:
                        lines = [
                            f"**{eff.name}.{fobj.fieldname}** (`{fobj.fieldtype}`)",
                            f"- Label: {fobj.label or fobj.fieldname}",
                        ]
                        if fobj.options:
                            lines.append(f"- Options: `{fobj.options}`")
                        if fobj.is_custom:
                            lines.append(f"- Custom Field ({fobj.source_app})")
                        return lsp.Hover(
                            contents=lsp.MarkupContent(
                                kind=lsp.MarkupKind.Markdown,
                                value="\n".join(lines),
                            )
                        )

        # 3. Hooks jinja method/filter or built-in filter hover
        for contrib in _collect_hooks_jinja_contributions(self._engine, roots):
            if contrib.name == expr:
                return lsp.Hover(
                    contents=lsp.MarkupContent(
                        kind=lsp.MarkupKind.Markdown,
                        value=f"**Jinja {contrib.kind}** `{contrib.name}`\n\nTarget: `{contrib.dotted_path}` (`{contrib.app_name}`)",
                    )
                )
        for fname, doc in _BUILTIN_JINJA_FILTERS:
            if fname == expr:
                return lsp.Hover(
                    contents=lsp.MarkupContent(
                        kind=lsp.MarkupKind.Markdown,
                        value=f"**Jinja built-in filter** `{fname}`\n\n{doc}",
                    )
                )
        return None

    def complete(
        self,
        source: str,
        *,
        file_path: str,
        position: lsp.Position,
        explicit_doctype: str | None = None,
    ) -> lsp.CompletionList | None:
        smap = SourceMap(source)
        cursor_offset = smap.from_position(position.line, position.character)
        block = _active_jinja_block(source, cursor_offset)
        if block is None:
            return None

        _, _, expr_prefix = block
        roots = self._authorized_roots()
        root_dt = explicit_doctype or _resolve_print_format_doctype(file_path, roots)

        # 1. Pipe filter completion: `{{ value | <prefix> }}`
        filt_m = _FILTER_PIPE_RE.search(expr_prefix)
        if filt_m:
            q = filt_m.group(1).lower()
            replace_range = lsp.Range(
                start=lsp.Position(
                    line=position.line, character=max(0, position.character - len(filt_m.group(1)))
                ),
                end=position,
            )
            items: list[lsp.CompletionItem] = []
            for fname, doc in _BUILTIN_JINJA_FILTERS:
                if not q or q in fname.lower():
                    items.append(
                        lsp.CompletionItem(
                            label=fname,
                            kind=lsp.CompletionItemKind.Function,
                            detail="Jinja built-in filter",
                            documentation=doc,
                            insert_text=fname,
                            text_edit=lsp.TextEdit(range=replace_range, new_text=fname),
                            sort_text="1",
                        )
                    )
            for contrib in _collect_hooks_jinja_contributions(self._engine, roots):
                if contrib.kind != "filter":
                    continue
                if not q or q in contrib.name.lower():
                    items.append(
                        lsp.CompletionItem(
                            label=contrib.name,
                            kind=lsp.CompletionItemKind.Function,
                            detail=f"Jinja filter · {contrib.app_name} ({contrib.dotted_path})",
                            insert_text=contrib.name,
                            text_edit=lsp.TextEdit(range=replace_range, new_text=contrib.name),
                            sort_text="0",
                        )
                    )
            return lsp.CompletionList(is_incomplete=False, items=items) if items else None

        # 2. Frappe Jinja safe namespace: `{{ frappe.<prefix> }}`
        frappe_m = _FRAPPE_ATTR_RE.search(expr_prefix)
        if frappe_m:
            ns_prefix, member_prefix = frappe_m.group(1), frappe_m.group(2)
            full_prefix = f"{ns_prefix}."
            q = member_prefix.lower()
            replace_range = lsp.Range(
                start=lsp.Position(
                    line=position.line, character=max(0, position.character - len(member_prefix))
                ),
                end=position,
            )
            seen: set[str] = set()
            items = []
            for full_name, (sig, doc) in _FRAPPE_JINJA_EXPORTS.items():
                if not full_name.startswith(full_prefix):
                    continue
                rest = full_name[len(full_prefix) :]
                if "." in rest:
                    sub = rest.split(".", 1)[0]
                    if sub not in seen and (not q or sub.startswith(q)):
                        seen.add(sub)
                        items.append(
                            lsp.CompletionItem(
                                label=sub,
                                kind=lsp.CompletionItemKind.Module,
                                detail=f"Frappe Jinja namespace `{ns_prefix}.{sub}`",
                                insert_text=sub,
                                text_edit=lsp.TextEdit(range=replace_range, new_text=sub),
                                sort_text="1",
                            )
                        )
                    continue
                if rest not in seen and (not q or q in rest.lower()):
                    seen.add(rest)
                    items.append(
                        lsp.CompletionItem(
                            label=rest,
                            kind=lsp.CompletionItemKind.Method,
                            detail=sig,
                            documentation=doc,
                            insert_text=rest,
                            text_edit=lsp.TextEdit(range=replace_range, new_text=rest),
                            sort_text="0" if rest.lower().startswith(q) else "1",
                        )
                    )
            return lsp.CompletionList(is_incomplete=False, items=items) if items else None

        bindings = self.resolve_lexical_bindings(source, cursor_offset, root_doctype=root_dt)

        # 3. `var.get_formatted("<prefix>")`
        fmt_m = _GET_FORMATTED_RE.search(expr_prefix)
        if fmt_m:
            var_name, field_prefix = fmt_m.group(1), fmt_m.group(3)
            bound_dt = bindings.get(var_name)
            if not bound_dt:
                return None
            replace_range = lsp.Range(
                start=lsp.Position(
                    line=position.line, character=max(0, position.character - len(field_prefix))
                ),
                end=position,
            )
            return self._complete_bound_fields(bound_dt, field_prefix, replace_range)

        # 4. `var.<field_prefix>`
        attr_m = _VAR_ATTR_RE.search(expr_prefix)
        if attr_m:
            var_name, field_prefix = attr_m.group(1), attr_m.group(2)
            bound_dt = bindings.get(var_name)
            if not bound_dt:
                return None
            replace_range = lsp.Range(
                start=lsp.Position(
                    line=position.line, character=max(0, position.character - len(field_prefix))
                ),
                end=position,
            )
            return self._complete_bound_fields(bound_dt, field_prefix, replace_range)

        # 5. Top-level Jinja globals: hooks `jinja["methods"]`, static macros (including include/extends), and bound vars
        bare_m = _BARE_IDENT_RE.search(expr_prefix)
        if bare_m:
            ident_prefix = bare_m.group(1)
            q = ident_prefix.lower()
            replace_range = lsp.Range(
                start=lsp.Position(
                    line=position.line, character=max(0, position.character - len(ident_prefix))
                ),
                end=position,
            )
            items = []
            seen_globals: set[str] = set()
            for contrib in _collect_hooks_jinja_contributions(self._engine, roots):
                if contrib.kind != "method":
                    continue
                if contrib.name not in seen_globals and (not q or q in contrib.name.lower()):
                    seen_globals.add(contrib.name)
                    items.append(
                        lsp.CompletionItem(
                            label=contrib.name,
                            kind=lsp.CompletionItemKind.Function,
                            detail=f"Jinja method · {contrib.app_name} ({contrib.dotted_path})",
                            insert_text=contrib.name,
                            text_edit=lsp.TextEdit(range=replace_range, new_text=contrib.name),
                            sort_text="0" if contrib.name.lower().startswith(q) else "1",
                        )
                    )
            for mname, msig in self._collect_static_macros(source, file_path, roots).items():
                if mname not in seen_globals and (not q or q in mname.lower()):
                    seen_globals.add(mname)
                    items.append(
                        lsp.CompletionItem(
                            label=mname,
                            kind=lsp.CompletionItemKind.Function,
                            detail=msig,
                            insert_text=mname,
                            text_edit=lsp.TextEdit(range=replace_range, new_text=mname),
                            sort_text="0" if mname.lower().startswith(q) else "1",
                        )
                    )
            for vname, vdt in bindings.items():
                if vdt and vname not in seen_globals and (not q or q in vname.lower()):
                    seen_globals.add(vname)
                    items.append(
                        lsp.CompletionItem(
                            label=vname,
                            kind=lsp.CompletionItemKind.Variable,
                            detail=f"Bound DocType: {vdt}",
                            insert_text=vname,
                            text_edit=lsp.TextEdit(range=replace_range, new_text=vname),
                            sort_text="0" if vname.lower().startswith(q) else "1",
                        )
                    )
            if items:
                return lsp.CompletionList(is_incomplete=False, items=items)

        return None

    def _complete_bound_fields(
        self, doctype: str, prefix: str, replace_range: lsp.Range
    ) -> lsp.CompletionList | None:
        eff = self._merger.get_effective_doctype(doctype, include_behavior=False)
        if eff is None:
            return None
        q = prefix.lower()
        items: list[lsp.CompletionItem] = []
        for fname, fobj in eff.fields.items():
            if fobj.fieldtype in LAYOUT_FIELD_TYPES:
                continue
            if q and q not in fname.lower():
                continue
            prov = f" [Custom · {fobj.source_app}]" if fobj.is_custom else ""
            items.append(
                lsp.CompletionItem(
                    label=fname,
                    kind=lsp.CompletionItemKind.Field,
                    detail=f"{fobj.fieldtype} · {eff.name}{prov}",
                    documentation=fobj.label or None,
                    insert_text=fname,
                    text_edit=lsp.TextEdit(range=replace_range, new_text=fname),
                    sort_text="0" if fname.lower().startswith(q) else "1",
                )
            )
        items.sort(key=lambda i: (i.sort_text or "1", i.label))
        return lsp.CompletionList(is_incomplete=len(items) > 30, items=items[:30]) if items else None

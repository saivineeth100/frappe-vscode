"""Editor Intelligence Service (C12): completions, inlay hints, and document outline.

Provides SQLite- and overlay-backed editor projections for:
- F018: Qualified DocType autocomplete (ordinary cap 10 / Single cap 20, quote-safe edits)
- F019: Owner-aware parent/child field autocomplete (cap 30, layout fields excluded)
- F020: Reversible DocType JSON IntelliSense (`fetch_from`, `eval:`, `link_filters`, `options`)
- F021: VersionedRegistry-driven Python, `doc.*`, and JS API method completion
- F082: Inlay hints (bound document variables) and Document Outline (DocType JSON, `patches.txt`)
"""

from __future__ import annotations

import os
import re
from typing import Any

from lsprotocol import types as lsp

from frappe_engine.bench_graph import FrappeEngine, normalize_completion_query as _norm_query
from frappe_engine.diagnostics.facts.json import (
    EncodedLinkFilterUnit,
    JsonArray,
    JsonMember,
    JsonObject,
    JsonString,
    extract_encoded_link_filters,
    parse_json_document,
)
from frappe_engine.js_analyzer import extract_js_cursor_context
from frappe_engine.parso_analyzer import (
    extract_call_at_position,
    extract_python_attribute_context,
    analyze_python,
)
from frappe_engine.patches import parse_patches_document
from frappe_engine.registry import (
    ArgRole,
    DOCFIELD_MUTABLE_PROPERTIES,
    FILTER_OPERATORS,
    LAYOUT_FIELD_TYPES,
)
from frappe_engine.schema_merger import EffectiveDocType, SchemaMerger
from frappe_engine.spans import SourceMap, SourceSpan

ORDINARY_DOCTYPE_CAP = 10
SINGLE_DOCTYPE_CAP = 20
FIELD_CAP = 30

_EVAL_KEYS = frozenset({"depends_on", "mandatory_depends_on", "read_only_depends_on", "default"})
_EVAL_DOC_FIELD_RE = re.compile(r"(?:^|[^A-Za-z0-9_])(doc|parent)\.([A-Za-z0-9_]*)$")
_PY_METHOD_PREFIX_RE = re.compile(r"(?:^|[^A-Za-z0-9_])((?:frappe(?:\.[a-z_][a-z0-9_]*)*))\.([A-Za-z0-9_]*)$")
_JS_METHOD_PREFIX_RE = re.compile(r"(?:^|[^A-Za-z0-9_])((?:frappe(?:\.[a-z_][a-z0-9_]*)*)|frm)\.([A-Za-z0-9_]*)$")
_TABLE_FIELD_TYPES = frozenset({"Table", "Table MultiSelect"})


def _lsp_range_from_span(smap: SourceMap, span: SourceSpan) -> lsp.Range:
    start_line, start_col = smap.to_position(span.start)
    end_line, end_col = smap.to_position(span.end)
    return lsp.Range(
        start=lsp.Position(line=start_line, character=start_col),
        end=lsp.Position(line=end_line, character=end_col),
    )


def _utf16_pos_to_offset(smap: SourceMap, position: lsp.Position) -> int:
    return smap.from_position(position.line, position.character)


def _decoded_cursor_index(jstr: JsonString, raw_offset: int) -> int | None:
    """Map a raw document offset inside *jstr* quotes to its decoded character index."""
    starts = jstr.char_raw_starts
    if not starts or raw_offset < starts[0] or raw_offset > starts[-1]:
        return None
    # Binary search / linear scan (JSON strings in DocType fields are short)
    idx = 0
    for i, raw_pos in enumerate(starts):
        if raw_pos <= raw_offset:
            idx = i
        else:
            break
    return min(idx, len(jstr.value))


class EditorIntelligenceService:
    """Stateless-per-request C12 editor intelligence service over :class:`FrappeEngine`."""

    def __init__(self, engine: FrappeEngine) -> None:
        self._engine = engine
        self._merger = SchemaMerger(engine)

    @property
    def engine(self) -> FrappeEngine:
        return self._engine

    def _get_merger(self) -> SchemaMerger:
        if self._merger.engine is not self._engine:
            self._merger = SchemaMerger(self._engine)
        return self._merger

    # ------------------------------------------------------------------
    # F018: DocType Autocomplete
    # ------------------------------------------------------------------

    def complete_doctypes(
        self,
        prefix: str,
        *,
        within_string: bool = True,
        single_only: bool = False,
        replace_range: lsp.Range | None = None,
    ) -> lsp.CompletionList:
        cap = SINGLE_DOCTYPE_CAP if single_only else ORDINARY_DOCTYPE_CAP
        # Request cap + 1 to accurately compute is_incomplete
        matches = self._engine.search_doctypes(
            prefix,
            max_count=cap + 1,
            single_only=single_only,
        )
        is_incomplete = len(matches) > cap
        trimmed = matches[:cap]
        from frappe_vscode.utils import build_doctype_completion_item

        items = [
            build_doctype_completion_item(
                dt_name,
                self._engine.get_doctype(dt_name),
                within_string=within_string,
                replace_range=replace_range,
                query=prefix,
            )
            for dt_name in trimmed
        ]
        return lsp.CompletionList(is_incomplete=is_incomplete, items=items)

    # ------------------------------------------------------------------
    # F019: Field Autocomplete
    # ------------------------------------------------------------------

    def complete_fields(
        self,
        doctype: str,
        prefix: str,
        *,
        within_string: bool = True,
        existing_fields: tuple[str, ...] | set[str] = (),
        table_only: bool = False,
        link_only: bool = False,
        include_runtime: bool = False,
        replace_range: lsp.Range | None = None,
    ) -> lsp.CompletionList | None:
        eff: EffectiveDocType | None = self._get_merger().get_effective_doctype(
            doctype, include_behavior=False
        )
        if eff is None:
            return None
        q = _norm_query(prefix)
        excluded = set(existing_fields)
        candidates: list[tuple[str, lsp.CompletionItem]] = []
        for fname, fobj in eff.fields.items():
            if fname in excluded:
                continue
            if fobj.fieldtype in LAYOUT_FIELD_TYPES:
                continue
            if table_only and fobj.fieldtype not in _TABLE_FIELD_TYPES:
                continue
            if link_only and fobj.fieldtype != "Link":
                continue
            norm_fname = _norm_query(fname)
            if q and q not in norm_fname:
                continue
            insert_text = fname if within_string else f'"{fname}"'
            text_edit = (
                lsp.TextEdit(range=replace_range, new_text=insert_text)
                if replace_range is not None
                else None
            )
            provenance = f" [Custom · {fobj.source_app}]" if fobj.is_custom else ""
            target = f" → {fobj.options}" if fobj.options and fobj.fieldtype in ("Link", "Table", "Table MultiSelect") else ""
            sort_prefix = "0" if norm_fname.startswith(q) else "1"
            label_desc = (
                f"Custom · {fobj.source_app}"
                if fobj.is_custom and fobj.source_app
                else (fobj.label or eff.name)
            )
            md_lines = [f"**Field:** `{fname}`"]
            if fobj.label:
                md_lines.append(f"**Label:** {fobj.label}")
            md_lines.append(f"**Type:** {fobj.fieldtype}{target}")
            md_lines.append(f"**DocType:** `{eff.name}`")
            if fobj.is_custom and fobj.source_app:
                md_lines.append(f"**Source:** Custom Field (`{fobj.source_app}`)")
            candidates.append(
                (
                    f"{sort_prefix}:{fname}",
                    lsp.CompletionItem(
                        label=fname,
                        kind=lsp.CompletionItemKind.Field,
                        detail=f"{fobj.fieldtype}{target}{provenance}",
                        label_details=lsp.CompletionItemLabelDetails(
                            detail=f" · {fobj.fieldtype}{target}",
                            description=label_desc,
                        ),
                        documentation=lsp.MarkupContent(
                            kind=lsp.MarkupKind.Markdown,
                            value="  \n".join(md_lines),
                        ),
                        insert_text=insert_text,
                        text_edit=text_edit,
                        sort_text=sort_prefix,
                    ),
                )
            )
        if include_runtime and not table_only and not link_only:
            for rf_name, rf in (getattr(eff, "runtime_fields", {}) or {}).items():
                if rf_name in excluded or rf_name in eff.fields:
                    continue
                norm_rf = _norm_query(rf_name)
                if q and q not in norm_rf:
                    continue
                insert_text = rf_name if within_string else f'"{rf_name}"'
                text_edit = (
                    lsp.TextEdit(range=replace_range, new_text=insert_text)
                    if replace_range is not None
                    else None
                )
                sort_prefix = "0" if norm_rf.startswith(q) else "1"
                candidates.append(
                    (
                        f"{sort_prefix}:{rf_name}",
                        lsp.CompletionItem(
                            label=rf_name,
                            kind=lsp.CompletionItemKind.Property,
                            detail=f"Runtime field ({rf.source}) · {eff.name}",
                            label_details=lsp.CompletionItemLabelDetails(
                                detail=" · Runtime",
                                description=eff.name,
                            ),
                            documentation=lsp.MarkupContent(
                                kind=lsp.MarkupKind.Markdown,
                                value=(
                                    f"**Runtime Field:** `{rf_name}`  \n"
                                    f"**DocType:** `{eff.name}`  \n"
                                    f"**Source:** `{rf.source}` (in-memory only, not a DB column)"
                                ),
                            ),
                            insert_text=insert_text,
                            text_edit=text_edit,
                            sort_text=sort_prefix,
                        ),
                    )
                )
        candidates.sort(key=lambda pair: pair[0])
        is_incomplete = len(candidates) > FIELD_CAP
        return lsp.CompletionList(
            is_incomplete=is_incomplete,
            items=[item for _, item in candidates[:FIELD_CAP]],
        )

    # ------------------------------------------------------------------
    # F020: Reversible DocType JSON IntelliSense
    # ------------------------------------------------------------------

    def complete_json_document(
        self,
        source: str,
        file_path: str,
        position: lsp.Position,
    ) -> lsp.CompletionList | None:
        smap = SourceMap(source)
        doc = parse_json_document(source, source_map=smap)
        # Refuse malformed JSON or malformed escapes rather than guessing ranges
        if doc.errors or not isinstance(doc.root, JsonObject):
            return None

        root = doc.root
        dt_name_node = root.get("name")
        fields_node = root.get("fields")
        if not isinstance(fields_node, JsonArray):
            return None

        doctype_name = dt_name_node.value if isinstance(dt_name_node, JsonString) else None
        raw_offset = _utf16_pos_to_offset(smap, position)

        # Build local field map from the live JSON buffer so unsaved edits work
        local_link_targets: dict[str, str] = {}
        local_value_fields: list[tuple[str, str, str]] = []
        target_field_obj: JsonObject | None = None
        target_member: JsonMember | None = None

        for elem in fields_node.elements:
            if not isinstance(elem, JsonObject):
                continue
            fn_node = elem.get("fieldname")
            ft_node = elem.get("fieldtype")
            opt_node = elem.get("options")
            if isinstance(fn_node, JsonString) and isinstance(ft_node, JsonString):
                if ft_node.value not in LAYOUT_FIELD_TYPES:
                    local_value_fields.append(
                        (
                            fn_node.value,
                            ft_node.value,
                            opt_node.value if isinstance(opt_node, JsonString) else "",
                        )
                    )
                if ft_node.value == "Link" and isinstance(opt_node, JsonString) and opt_node.value:
                    local_link_targets[fn_node.value] = opt_node.value
            if elem.span.start <= raw_offset <= elem.span.end:
                target_field_obj = elem
                for member in elem.members:
                    if isinstance(member.value, JsonString):
                        if member.value.span.start <= raw_offset <= member.value.span.end:
                            target_member = member
                            break

        if target_field_obj is None or target_member is None:
            return None
        val_node = target_member.value
        if not isinstance(val_node, JsonString):
            return None

        decoded_idx = _decoded_cursor_index(val_node, raw_offset)
        if decoded_idx is None:
            return None
        key_name = target_member.key.value
        decoded_prefix = val_node.value[:decoded_idx]

        # 1. fetch_from: "<link_field>.<target_field>"
        if key_name == "fetch_from":
            if "." in decoded_prefix:
                link_field, field_prefix = decoded_prefix.split(".", 1)
                target_dt = local_link_targets.get(link_field)
                if not target_dt and doctype_name:
                    eff = self._get_merger().get_effective_doctype(doctype_name, include_behavior=False)
                    if eff and link_field in eff.fields and eff.fields[link_field].fieldtype == "Link":
                        target_dt = eff.fields[link_field].options
                if not target_dt:
                    return None
                seg_start = len(link_field) + 1
                raw_span = val_node.decoded_to_raw_span(seg_start, decoded_idx)
                return self.complete_fields(
                    target_dt,
                    field_prefix,
                    within_string=True,
                    replace_range=_lsp_range_from_span(smap, raw_span),
                )
            # First segment: suggest proven Link fields on current DocType
            raw_span = val_node.decoded_to_raw_span(0, decoded_idx)
            replace_range = _lsp_range_from_span(smap, raw_span)
            q = decoded_prefix.lower()
            items = [
                lsp.CompletionItem(
                    label=fn,
                    kind=lsp.CompletionItemKind.Field,
                    detail=f"Link → {target}",
                    insert_text=fn,
                    text_edit=lsp.TextEdit(range=replace_range, new_text=fn),
                    sort_text="0" if fn.lower().startswith(q) else "1",
                )
                for fn, target in sorted(local_link_targets.items())
                if not q or q in fn.lower()
            ]
            return lsp.CompletionList(is_incomplete=False, items=items)

        # 2. eval: expressions in depends_on / mandatory_depends_on / read_only_depends_on / default
        if key_name in _EVAL_KEYS:
            stripped = decoded_prefix.lstrip()
            if not stripped.startswith("eval:"):
                return None
            match = _EVAL_DOC_FIELD_RE.search(decoded_prefix)
            if not match:
                return None
            receiver, field_prefix = match.group(1), match.group(2)
            if receiver != "doc":
                return None
            prefix_start = decoded_idx - len(field_prefix)
            raw_span = val_node.decoded_to_raw_span(prefix_start, decoded_idx)
            replace_range = _lsp_range_from_span(smap, raw_span)
            if doctype_name and self._engine.get_doctype(doctype_name) is not None:
                return self.complete_fields(
                    doctype_name,
                    field_prefix,
                    within_string=True,
                    replace_range=replace_range,
                )
            q = field_prefix.lower()
            items = [
                lsp.CompletionItem(
                    label=fn,
                    kind=lsp.CompletionItemKind.Field,
                    detail=ft,
                    insert_text=fn,
                    text_edit=lsp.TextEdit(range=replace_range, new_text=fn),
                    sort_text="0" if fn.lower().startswith(q) else "1",
                )
                for fn, ft, _ in local_value_fields
                if not q or q in fn.lower()
            ]
            return lsp.CompletionList(is_incomplete=len(items) > FIELD_CAP, items=items[:FIELD_CAP])

        # 3. link_filters: encoded JSON array string e.g. '[["Customer","disabled","=",0]]'
        if key_name == "link_filters":
            for unit in extract_encoded_link_filters(doc):
                if unit.host_string.span == val_node.span:
                    return self._complete_encoded_link_filters(unit, decoded_idx, smap)
            return None

        # 4. options on Link / Table / Table MultiSelect / Dynamic Link
        if key_name == "options":
            ft_node = target_field_obj.get("fieldtype")
            ft_val = ft_node.value if isinstance(ft_node, JsonString) else ""
            raw_span = val_node.decoded_to_raw_span(0, decoded_idx)
            replace_range = _lsp_range_from_span(smap, raw_span)
            if ft_val in ("Link", "Table", "Table MultiSelect"):
                return self.complete_doctypes(
                    decoded_prefix, within_string=True, replace_range=replace_range
                )
            if ft_val == "Dynamic Link":
                q = decoded_prefix.lower()
                items = [
                    lsp.CompletionItem(
                        label=fn,
                        kind=lsp.CompletionItemKind.Field,
                        detail=f"Link → {target}",
                        insert_text=fn,
                        text_edit=lsp.TextEdit(range=replace_range, new_text=fn),
                    )
                    for fn, target in sorted(local_link_targets.items())
                    if not q or q in fn.lower()
                ]
                return lsp.CompletionList(is_incomplete=False, items=items)

        return None

    def _complete_encoded_link_filters(
        self,
        unit: EncodedLinkFilterUnit,
        decoded_cursor: int,
        outer_smap: SourceMap,
    ) -> lsp.CompletionList | None:
        inner_doc = unit.inner_doc
        if inner_doc.errors or not isinstance(inner_doc.root, JsonArray):
            return None

        default_target_dt = unit.default_target_doctype

        for item in inner_doc.root.elements:
            if not isinstance(item, JsonArray):
                continue
            if not (item.span.start <= decoded_cursor <= item.span.end):
                continue
            elems = item.elements
            for elem_idx, elem in enumerate(elems):
                if not isinstance(elem, JsonString):
                    continue
                if not (elem.span.start <= decoded_cursor <= elem.span.end):
                    continue
                inner_idx = _decoded_cursor_index(elem, decoded_cursor)
                if inner_idx is None:
                    return None
                inner_prefix = elem.value[:inner_idx]
                # Compose inner decoded-to-raw span -> outer decoded-to-raw span -> LSP UTF-16 range
                inner_raw = elem.decoded_to_raw_span(0, inner_idx)
                outer_raw = unit.to_host_span(inner_raw.start, inner_raw.end)
                replace_range = _lsp_range_from_span(outer_smap, outer_raw)

                # Determine whether tuple is 4-element [DocType, field, op, val] or 3-element [field, op, val]
                is_four_tuple = len(elems) >= 4 or (
                    len(elems) >= 1
                    and isinstance(elems[0], JsonString)
                    and self._engine.get_doctype(elems[0].value) is not None
                )
                if is_four_tuple:
                    if elem_idx == 0:
                        return self.complete_doctypes(
                            inner_prefix, within_string=True, replace_range=replace_range
                        )
                    if elem_idx == 1 and isinstance(elems[0], JsonString):
                        return self.complete_fields(
                            elems[0].value,
                            inner_prefix,
                            within_string=True,
                            replace_range=replace_range,
                        )
                    if elem_idx == 2:
                        return self._complete_filter_operators(inner_prefix, replace_range)
                else:
                    if elem_idx == 0 and default_target_dt:
                        return self.complete_fields(
                            default_target_dt,
                            inner_prefix,
                            within_string=True,
                            replace_range=replace_range,
                        )
                    if elem_idx == 1:
                        return self._complete_filter_operators(inner_prefix, replace_range)
        return None

    def _complete_filter_operators(
        self, prefix: str, replace_range: lsp.Range
    ) -> lsp.CompletionList:
        q = prefix.lower()
        items = [
            lsp.CompletionItem(
                label=op,
                kind=lsp.CompletionItemKind.Operator,
                detail="Frappe filter operator",
                insert_text=op,
                text_edit=lsp.TextEdit(range=replace_range, new_text=op),
            )
            for op in FILTER_OPERATORS
            if not q or op.lower().startswith(q)
        ]
        return lsp.CompletionList(is_incomplete=False, items=items)

    # ------------------------------------------------------------------
    # F021: Registry-Driven Method Completion
    # ------------------------------------------------------------------

    def complete_registry_methods(
        self,
        source: str,
        language_id: str,
        position: lsp.Position,
    ) -> lsp.CompletionList | None:
        lines = source.splitlines()
        if not (0 <= position.line < len(lines)):
            return None
        line_text = lines[position.line]
        # Convert UTF-16 column to Python char offset on this line
        prefix_line = (
            line_text.encode("utf-16-le")[: 2 * position.character]
            .decode("utf-16-le", errors="ignore")
        )
        reg = self._engine.get_registry()
        frappe_ver = self._engine.get_frappe_major_version()
        lang = (language_id or "").lower()

        if lang in ("python", ""):
            m = _PY_METHOD_PREFIX_RE.search(prefix_line)
            if not m:
                return None
            ns_prefix, member_prefix = m.group(1), m.group(2)
            full_prefix = f"{ns_prefix}."
            specs = reg.py_methods
        elif lang in ("javascript", "javascriptreact"):
            m = _JS_METHOD_PREFIX_RE.search(prefix_line)
            if not m:
                return None
            ns_prefix, member_prefix = m.group(1), m.group(2)
            full_prefix = f"{ns_prefix}."
            specs = reg.js_methods
        else:
            return None

        q = member_prefix.lower()
        replace_start = max(0, position.character - len(member_prefix))
        replace_range = lsp.Range(
            start=lsp.Position(line=position.line, character=replace_start),
            end=position,
        )
        seen: set[str] = set()
        items: list[lsp.CompletionItem] = []
        for full_name, spec in specs.items():
            if not full_name.startswith(full_prefix):
                continue
            rest = full_name[len(full_prefix):]
            if "." in rest:
                # Direct child namespace (e.g. `db` under `frappe.`)
                sub_ns = rest.split(".", 1)[0]
                if sub_ns in seen or (q and not sub_ns.lower().startswith(q)):
                    continue
                seen.add(sub_ns)
                items.append(
                    lsp.CompletionItem(
                        label=sub_ns,
                        kind=lsp.CompletionItemKind.Module,
                        detail=f"Frappe namespace `{ns_prefix}.{sub_ns}`",
                        insert_text=sub_ns,
                        text_edit=lsp.TextEdit(range=replace_range, new_text=sub_ns),
                        sort_text="1",
                    )
                )
                continue
            if rest in seen or (q and q not in rest.lower()):
                continue
            seen.add(rest)
            deprecated = (
                spec.deprecation is not None
                and spec.deprecation.applies_to_version(frappe_ver)
            )
            items.append(
                lsp.CompletionItem(
                    label=rest,
                    kind=lsp.CompletionItemKind.Method,
                    detail=spec.signature,
                    documentation=getattr(spec, "summary", None) or None,
                    tags=[lsp.CompletionItemTag.Deprecated] if deprecated else None,
                    insert_text=rest,
                    text_edit=lsp.TextEdit(range=replace_range, new_text=rest),
                    sort_text="0" if rest.lower().startswith(q) else "1",
                )
            )
        if not items:
            return None
        items.sort(key=lambda item: (item.sort_text or "1", item.label))
        return lsp.CompletionList(is_incomplete=False, items=items)

    # ------------------------------------------------------------------
    # Unified Document Completion Entrypoint
    # ------------------------------------------------------------------

    def complete_document(
        self,
        source: str,
        *,
        language_id: str,
        file_path: str,
        position: lsp.Position,
    ) -> lsp.CompletionList | None:
        lang = (language_id or "").lower()
        if lang == "json" or file_path.lower().endswith(".json"):
            return self.complete_json_document(source, file_path, position)

        reg = self._engine.get_registry()
        merger = self._get_merger()

        if lang in ("python", ""):
            py_ver = self._engine.get_snapshot().discovery.python_version
            controllers, events = merger.document_bindings(file_path)
            ctx = extract_call_at_position(
                source,
                position.line + 1,
                position.character,
                py_version=py_ver,
                registry=reg,
                schema_merger=merger,
                controller_doctype=controllers,
                doc_event_doctypes=events,
            )
            if ctx is not None:
                spec = (
                    reg.doc_methods.get(ctx.doc_method_name)
                    if ctx.is_doc_method
                    else reg.py_methods.get(ctx.callee)
                )
                role = (
                    spec.role_at_cursor(
                        ctx.arg_index, ctx.active_kwarg, in_fields_list=ctx.in_fields_list
                    )
                    if spec is not None
                    else None
                )
                replace_range = (
                    lsp.Range(
                        start=lsp.Position(
                            line=position.line,
                            character=max(0, position.character - len(ctx.prefix)),
                        ),
                        end=position,
                    )
                    if ctx.within_string
                    else None
                )
                if ctx.is_dict_doc and ctx.dict_doc_slot:
                    if ctx.dict_doc_slot == "doctype_value":
                        return self.complete_doctypes(
                            ctx.prefix,
                            within_string=ctx.within_string,
                            replace_range=replace_range,
                        )
                    if ctx.dict_doc_slot == "child_field_key" and ctx.child_doctype_arg:
                        return self.complete_fields(
                            ctx.child_doctype_arg,
                            ctx.prefix,
                            within_string=ctx.within_string,
                            existing_fields=ctx.existing_fields,
                            include_runtime=True,
                            replace_range=replace_range,
                        )
                    if ctx.dict_doc_slot == "field_key" and ctx.doctype_arg:
                        return self.complete_fields(
                            ctx.doctype_arg,
                            ctx.prefix,
                            within_string=ctx.within_string,
                            existing_fields=ctx.existing_fields,
                            include_runtime=True,
                            replace_range=replace_range,
                        )
                include_rt = bool(ctx.is_dict_doc or ctx.is_doc_method)
                if role == ArgRole.SINGLE_DOCTYPE:
                    return self.complete_doctypes(
                        ctx.prefix,
                        within_string=ctx.within_string,
                        single_only=True,
                        replace_range=replace_range,
                    )
                if role == ArgRole.DOCTYPE:
                    return self.complete_doctypes(
                        ctx.prefix,
                        within_string=ctx.within_string,
                        single_only=False,
                        replace_range=replace_range,
                    )
                if role in (ArgRole.FIELD, ArgRole.FIELDS) and ctx.doctype_arg:
                    return self.complete_fields(
                        ctx.doctype_arg,
                        ctx.prefix,
                        within_string=ctx.within_string,
                        existing_fields=ctx.existing_fields,
                        include_runtime=include_rt,
                        replace_range=replace_range,
                    )
                if role == ArgRole.TABLE_FIELD and ctx.doctype_arg:
                    return self.complete_fields(
                        ctx.doctype_arg,
                        ctx.prefix,
                        within_string=ctx.within_string,
                        table_only=True,
                        replace_range=replace_range,
                    )

            attr_ctx = extract_python_attribute_context(
                source,
                position.line + 1,
                position.character,
                py_version=py_ver,
                registry=reg,
                schema_merger=merger,
                controller_doctype=controllers,
                doc_event_doctypes=events,
            )
            if attr_ctx is not None:
                replace_range = lsp.Range(
                    start=lsp.Position(
                        line=position.line,
                        character=max(0, position.character - len(attr_ctx.prefix)),
                    ),
                    end=position,
                )
                res = self.complete_fields(
                    attr_ctx.doctype,
                    attr_ctx.prefix,
                    within_string=True,
                    replace_range=replace_range,
                )
                if res is not None and not attr_ctx.query_table:
                    for name, mspec in reg.doc_methods.items():
                        if name.startswith(attr_ctx.prefix):
                            res.items.append(
                                lsp.CompletionItem(
                                    label=name,
                                    kind=lsp.CompletionItemKind.Method,
                                    detail=mspec.signature,
                                    insert_text=name,
                                    text_edit=lsp.TextEdit(range=replace_range, new_text=name),
                                    sort_text="2",
                                )
                            )
                return res

            return self.complete_registry_methods(source, lang, position)

        if lang in ("javascript", "javascriptreact"):
            js_ctx = extract_js_cursor_context(
                source,
                position.line + 1,
                position.character,
                file_path=file_path,
                registry=reg,
            )
            if js_ctx is not None:
                replace_range = (
                    lsp.Range(
                        start=lsp.Position(
                            line=position.line,
                            character=max(0, position.character - len(js_ctx.prefix)),
                        ),
                        end=position,
                    )
                    if js_ctx.within_string
                    else None
                )
                if js_ctx.kind == "db_single_doctype":
                    return self.complete_doctypes(
                        js_ctx.prefix,
                        within_string=js_ctx.within_string,
                        single_only=True,
                        replace_range=replace_range,
                    )
                if js_ctx.kind in ("form_doctype", "db_doctype"):
                    return self.complete_doctypes(
                        js_ctx.prefix,
                        within_string=js_ctx.within_string,
                        replace_range=replace_range,
                    )
                if js_ctx.kind == "docfield_property":
                    q = js_ctx.prefix.lower()
                    return lsp.CompletionList(
                        is_incomplete=False,
                        items=[
                            lsp.CompletionItem(
                                label=str(prop),
                                kind=lsp.CompletionItemKind.Property,
                                detail="Frappe DocField property",
                                insert_text=str(prop) if js_ctx.within_string else f'"{prop}"',
                                text_edit=(
                                    lsp.TextEdit(range=replace_range, new_text=str(prop))
                                    if replace_range is not None
                                    else None
                                ),
                            )
                            for prop in DOCFIELD_MUTABLE_PROPERTIES
                            if not q or str(prop).startswith(q)
                        ],
                    )
                if js_ctx.kind == "filter_operator" and replace_range is not None:
                    return self._complete_filter_operators(js_ctx.prefix, replace_range)
                if js_ctx.kind == "filter_doctype":
                    items: list[lsp.CompletionItem] = []
                    seen_labels: set[str] = set()
                    is_inc = False
                    if js_ctx.doctype:
                        f_res = self.complete_fields(
                            js_ctx.doctype,
                            js_ctx.prefix,
                            within_string=js_ctx.within_string,
                            replace_range=replace_range,
                        )
                        if f_res is not None:
                            is_inc = is_inc or f_res.is_incomplete
                            for fi in f_res.items:
                                seen_labels.add(fi.label)
                                items.append(fi)
                    dt_res = self.complete_doctypes(
                        js_ctx.prefix,
                        within_string=js_ctx.within_string,
                        replace_range=replace_range,
                    )
                    is_inc = is_inc or dt_res.is_incomplete
                    for di in dt_res.items:
                        if di.label not in seen_labels:
                            di.sort_text = "2"
                            items.append(di)
                    return lsp.CompletionList(is_incomplete=is_inc, items=items)
                if js_ctx.doctype:
                    target_dt = (
                        js_ctx.filter_first
                        if getattr(js_ctx, "filter_first", None)
                        and self._engine.get_doctype(js_ctx.filter_first) is not None
                        else js_ctx.doctype
                    )
                    if js_ctx.kind == "child_field" and getattr(js_ctx, "table_field", None):
                        eff = merger.get_effective_doctype(target_dt, include_behavior=False)
                        child_eff = eff.child_tables.get(js_ctx.table_field) if eff else None
                        if child_eff is not None:
                            return self.complete_fields(
                                child_eff.name,
                                js_ctx.prefix,
                                within_string=js_ctx.within_string,
                                replace_range=replace_range,
                            )
                        return None
                    if js_ctx.kind == "frm_table_field":
                        return self.complete_fields(
                            target_dt,
                            js_ctx.prefix,
                            within_string=js_ctx.within_string,
                            table_only=True,
                            replace_range=replace_range,
                        )
                    if js_ctx.kind in ("frm_field", "frm_doc_attr", "db_field"):
                        return self.complete_fields(
                            target_dt,
                            js_ctx.prefix,
                            within_string=js_ctx.within_string,
                            replace_range=replace_range,
                        )
            return self.complete_registry_methods(source, lang, position)

        return None

    # ------------------------------------------------------------------
    # F082: Inlay Hints & Document Outline
    # ------------------------------------------------------------------

    def compute_inlay_hints(
        self,
        source: str,
        *,
        language_id: str,
        file_path: str,
        range_filter: lsp.Range | None = None,
        enabled: bool = True,
    ) -> list[lsp.InlayHint]:
        """Return inferred DocType inlay hints for bound Python document variables."""
        if not enabled or (language_id or "").lower() not in ("python", ""):
            return []
        reg = self._engine.get_registry()
        py_ver = self._engine.get_snapshot().discovery.python_version
        analysis = analyze_python(source, file_path=file_path, py_version=py_ver, registry=reg)
        lines = source.splitlines()
        hints: list[lsp.InlayHint] = []
        seen: set[tuple[int, str]] = set()
        for call in analysis.frappe_calls:
            if call.callee not in ("frappe.get_doc", "frappe.new_doc", "frappe.get_cached_doc"):
                continue
            dt_arg = call.doctype_arg
            if not dt_arg:
                continue
            if self._engine.get_doctype(dt_arg) is None:
                continue
            line_idx = call.line - 1
            if not (0 <= line_idx < len(lines)):
                continue
            if range_filter is not None and not (
                range_filter.start.line <= line_idx <= range_filter.end.line
            ):
                continue
            line_str = lines[line_idx]
            m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*", line_str)
            if not m:
                continue
            var_name = m.group(1)
            if (line_idx, var_name) in seen:
                continue
            seen.add((line_idx, var_name))
            hints.append(
                lsp.InlayHint(
                    position=lsp.Position(line=line_idx, character=m.end(1)),
                    label=f": {dt_arg}",
                    kind=lsp.InlayHintKind.Type,
                    padding_left=False,
                    padding_right=True,
                )
            )
        return hints

    def compute_document_symbols(
        self,
        source: str,
        *,
        language_id: str,
        file_path: str,
    ) -> list[lsp.DocumentSymbol]:
        """Return structured DocumentSymbol outline for DocType JSON and `patches.txt`."""
        base = os.path.basename(file_path).lower()
        if base == "patches.txt":
            return self._outline_patches_txt(source, file_path)
        if (language_id or "").lower() == "json" or base.endswith(".json"):
            return self._outline_doctype_json(source)
        return []

    def _outline_doctype_json(self, source: str) -> list[lsp.DocumentSymbol]:
        smap = SourceMap(source)
        doc = parse_json_document(source, source_map=smap)
        if doc.errors or not isinstance(doc.root, JsonObject):
            return []
        fields_node = doc.root.get("fields")
        if not isinstance(fields_node, JsonArray):
            return []

        sections: list[lsp.DocumentSymbol] = []
        current_section: lsp.DocumentSymbol | None = None

        for elem in fields_node.elements:
            if not isinstance(elem, JsonObject):
                continue
            fn_node = elem.get("fieldname")
            ft_node = elem.get("fieldtype")
            lbl_node = elem.get("label")
            if not isinstance(fn_node, JsonString):
                continue
            fieldname = fn_node.value
            fieldtype = ft_node.value if isinstance(ft_node, JsonString) else ""
            label = lbl_node.value if isinstance(lbl_node, JsonString) and lbl_node.value else fieldname
            elem_range = _lsp_range_from_span(smap, elem.span)
            sel_range = _lsp_range_from_span(smap, fn_node.span)

            if fieldtype in ("Tab Break", "Section Break"):
                sec_sym = lsp.DocumentSymbol(
                    name=label,
                    detail=fieldtype,
                    kind=lsp.SymbolKind.Namespace,
                    range=elem_range,
                    selection_range=sel_range,
                    children=[],
                )
                sections.append(sec_sym)
                current_section = sec_sym
            else:
                field_sym = lsp.DocumentSymbol(
                    name=fieldname,
                    detail=f"{fieldtype}" + (f" · {label}" if label != fieldname else ""),
                    kind=lsp.SymbolKind.Field,
                    range=elem_range,
                    selection_range=sel_range,
                )
                if current_section is not None and current_section.children is not None:
                    current_section.children.append(field_sym)
                else:
                    sections.append(field_sym)
        return sections

    def _outline_patches_txt(self, source: str, file_path: str) -> list[lsp.DocumentSymbol]:
        del file_path
        smap = SourceMap(source)
        parsed = parse_patches_document(source, source_map=smap)
        phase_groups: dict[str, lsp.DocumentSymbol] = {}
        result: list[lsp.DocumentSymbol] = []

        for section in parsed.sections:
            hdr_range = _lsp_range_from_span(smap, section.span)
            sym = lsp.DocumentSymbol(
                name=f"[{section.phase.value}]",
                detail="Patch phase",
                kind=lsp.SymbolKind.Namespace,
                range=hdr_range,
                selection_range=hdr_range,
                children=[],
            )
            phase_groups[section.phase.value] = sym
            result.append(sym)

        for entry in parsed.entries:
            ent_range = _lsp_range_from_span(smap, entry.line_span)
            mod_range = _lsp_range_from_span(smap, entry.span)
            detail = "inline execute" if entry.is_inline else "module patch"
            sym = lsp.DocumentSymbol(
                name=entry.execution_key,
                detail=detail,
                kind=lsp.SymbolKind.Module if entry.module_identity else lsp.SymbolKind.String,
                range=ent_range,
                selection_range=mod_range,
            )
            bucket_key = entry.phase.value
            parent = phase_groups.get(bucket_key)
            if parent is None:
                parent = lsp.DocumentSymbol(
                    name=f"{bucket_key} (implicit legacy)",
                    detail="Implicit patch phase",
                    kind=lsp.SymbolKind.Namespace,
                    range=ent_range,
                    selection_range=ent_range,
                    children=[],
                )
                phase_groups[bucket_key] = parent
                result.append(parent)
            if parent.children is not None:
                parent.children.append(sym)
        return result

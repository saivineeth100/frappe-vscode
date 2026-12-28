"""Navigation & Reference Service (C12): hooks, patches, endpoints, and bidirectional references.

Covers:
- F034 & F039: `hooks.py` dotted-path completion (cap 40) & bidirectional hook navigation
- F036 & F038: `patches.txt` phase/module completion & top-level `execute()` navigation
- F040: JS whitelisted method navigation (original + override definitions with eligibility metadata)
- F041: Bidirectional DocType & field Go-to-Definition and Find All References
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import os

from lsprotocol import types as lsp
from pygls import uris

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.dep_inspector import DepInspector
from frappe_engine.diagnostics.facts.json import (
    JsonArray,
    JsonObject,
    JsonString,
    parse_json_document,
)
from frappe_engine.hooks_evaluator import evaluate_bench_hooks
from frappe_engine.patches import PatchPhase, parse_patches_document
from frappe_engine.security import safe_read_text
from frappe_engine.spans import SourceMap

DOTTED_PATH_CAP = 40
_PATCH_PHASE_HEADERS = (
    f"[{PatchPhase.PRE_MODEL_SYNC.value}]",
    f"[{PatchPhase.POST_MODEL_SYNC.value}]",
)


@dataclass(frozen=True, slots=True)
class EndpointTarget:
    """Resolved Python definition for a JS `frappe.call` / `xcall` / `frm.call` endpoint."""

    dotted_path: str
    role: str  # "original" | "override"
    file_path: str
    line: int
    is_whitelisted: bool
    allow_guest: bool
    app_name: str | None = None
    signature: str | None = None

    def to_location(self) -> lsp.Location | None:
        target_uri = uris.from_fs_path(self.file_path)
        if not target_uri:
            return None
        line_idx = max(0, self.line - 1)
        pos = lsp.Position(line=line_idx, character=0)
        return lsp.Location(uri=target_uri, range=lsp.Range(start=pos, end=pos))


@dataclass(frozen=True, slots=True)
class ReferenceReport:
    """Structured Find All References outcome separating proven vs uncertain candidates."""

    target_kind: str  # "doctype" | "field"
    owner_doctype: str
    fieldname: str | None
    proven: tuple[lsp.Location, ...]
    uncertain: tuple[lsp.Location, ...]
    coverage_complete: bool


def _dotted_symbol_at_offset(source: str, start: int, end: int, offset: int) -> str | None:
    """Return the dotted Python identifier covering *offset* within ``source[start:end]``."""
    clamped = max(start, min(offset, end))
    left = clamped
    while left > start and (source[left - 1].isalnum() or source[left - 1] in "_."):
        left -= 1
    right = clamped
    while right < end and (source[right].isalnum() or source[right] in "_."):
        right += 1
    candidate = source[left:right].strip(".")
    if not candidate or not all(part.isidentifier() for part in candidate.split(".")):
        return None
    return candidate


def _location(file_path: str, line_1based: int, col_0based: int = 0) -> lsp.Location | None:
    target_uri = uris.from_fs_path(file_path)
    if not target_uri:
        return None
    line_idx = max(0, line_1based - 1)
    col_idx = max(0, col_0based)
    pos = lsp.Position(line=line_idx, character=col_idx)
    return lsp.Location(uri=target_uri, range=lsp.Range(start=pos, end=pos))


def _find_top_level_execute_line(file_path: str, authorized_roots: tuple[str, ...]) -> int | None:
    """Return the 1-based line of a top-level `def execute(...)` (never nested methods)."""
    try:
        text = safe_read_text(file_path, authorized_roots)
    except Exception:
        return None
    if not text:
        return None
    try:
        tree = ast.parse(text, filename=file_path)
    except SyntaxError:
        return None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "execute":
            return int(node.lineno)
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "execute":
                    return int(node.lineno)
    return None


class NavigationService:
    """C12 navigation, dotted-path completion, and bidirectional reference service."""

    def __init__(
        self,
        engine: FrappeEngine,
        *,
        dep_inspector: DepInspector | None = None,
    ) -> None:
        self._engine = engine
        self._inspector = dep_inspector or DepInspector(engine)

    def _authorized_roots(self) -> tuple[str, ...]:
        snap = self._engine.get_snapshot()
        roots: list[str] = []
        if snap.discovery.bench_root:
            roots.append(snap.discovery.bench_root)
        roots.extend(snap.discovery.app_paths.values())
        return tuple(dict.fromkeys(r for r in roots if r))

    # ------------------------------------------------------------------
    # F034: Dotted-Path Completion (cap 40, kind-filtered)
    # ------------------------------------------------------------------

    def complete_dotted_path(
        self,
        prefix: str,
        position: lsp.Position,
        *,
        within_string: bool = True,
        target_kind: str = "any",
    ) -> lsp.CompletionList | None:
        pass
        entries = self._engine.complete_python_path(
            prefix, target_kind=target_kind, max_count=DOTTED_PATH_CAP + 1
        )
        is_incomplete = len(entries) > DOTTED_PATH_CAP
        trimmed = entries[:DOTTED_PATH_CAP]
        if not trimmed:
            return None

        replace_start = max(0, position.character - len(prefix))
        replace_range = lsp.Range(
            start=lsp.Position(line=position.line, character=replace_start),
            end=position,
        )
        kind_map = {
            "package": lsp.CompletionItemKind.Module,
            "module": lsp.CompletionItemKind.Module,
            "class": lsp.CompletionItemKind.Class,
            "function": lsp.CompletionItemKind.Function,
            "method": lsp.CompletionItemKind.Method,
        }
        items: list[lsp.CompletionItem] = []
        for entry in trimmed:
            dotted = entry.get("insert") or entry.get("dotted_path") or entry.get("label", "")
            ekind = entry.get("kind", "module")
            lsp_kind = kind_map.get(ekind, lsp.CompletionItemKind.Module)
            new_text = dotted if within_string else f'"{dotted}"'
            items.append(
                lsp.CompletionItem(
                    label=dotted,
                    kind=lsp_kind,
                    detail=entry.get("detail") or ekind,
                    insert_text=new_text,
                    text_edit=lsp.TextEdit(range=replace_range, new_text=new_text)
                    if within_string
                    else None,
                    sort_text="0" if ekind not in ("module", "package") else "1",
                )
            )
        return lsp.CompletionList(is_incomplete=is_incomplete, items=items)

    # ------------------------------------------------------------------
    # F036 & F038: patches.txt Completion & Navigation
    # ------------------------------------------------------------------

    def complete_patches_txt(
        self,
        source: str,
        position: lsp.Position,
    ) -> lsp.CompletionList | None:
        lines = source.splitlines()
        if not (0 <= position.line < len(lines)):
            return None
        raw_line = lines[position.line]
        prefix_raw = (
            raw_line.encode("utf-16-le")[: 2 * position.character]
            .decode("utf-16-le", errors="ignore")
        )
        stripped = prefix_raw.lstrip()
        # Never offer completions inside comments or finally:
        if not stripped or stripped.startswith("#") or stripped.startswith("finally:"):
            return None
        if "#" in prefix_raw:
            return None

        # Inline execute: dotted callable completion (e.g. `execute:frappe.reload_doc`)
        if stripped.startswith("execute:"):
            after_exec = prefix_raw[prefix_raw.index("execute:") + len("execute:") :]
            # Extract trailing dotted identifier immediately before the cursor
            i = len(after_exec)
            while i > 0 and (after_exec[i - 1].isalnum() or after_exec[i - 1] in "_."):
                i -= 1
            dotted_prefix = after_exec[i:]
            if not dotted_prefix:
                return None
            return self.complete_dotted_path(
                dotted_prefix,
                position,
                within_string=True,
                target_kind="callable",
            )

        # Phase header completion: `[pre_model_sync]` / `[post_model_sync]`
        if stripped.startswith("["):
            q = stripped.lower()
            lead_ws = len(prefix_raw) - len(stripped)
            replace_range = lsp.Range(
                start=lsp.Position(line=position.line, character=lead_ws),
                end=position,
            )
            items = [
                lsp.CompletionItem(
                    label=hdr,
                    kind=lsp.CompletionItemKind.Keyword,
                    detail="Frappe patches.txt phase header",
                    insert_text=hdr,
                    text_edit=lsp.TextEdit(range=replace_range, new_text=hdr),
                )
                for hdr in _PATCH_PHASE_HEADERS
                if hdr.lower().startswith(q)
            ]
            return lsp.CompletionList(is_incomplete=False, items=items) if items else None

        # Module token completion (no spaces allowed in module identity)
        if " " in stripped or "\t" in stripped:
            return None
        return self.complete_dotted_path(
            stripped,
            position,
            within_string=True,
            target_kind="module",
        )

    def folding_ranges_in_patches_txt(self, source: str) -> list[lsp.FoldingRange]:
        """Return folding ranges for ``[pre_model_sync]`` / ``[post_model_sync]`` sections."""
        parsed = parse_patches_document(source)
        if not parsed.sections:
            return []
        lines = source.splitlines()
        total_lines = len(lines)
        ranges: list[lsp.FoldingRange] = []
        for idx, section in enumerate(parsed.sections):
            start_line = max(0, section.line - 1)
            next_start = (
                parsed.sections[idx + 1].line - 1
                if idx + 1 < len(parsed.sections)
                else total_lines
            )
            end_line = next_start - 1
            while end_line > start_line and end_line < total_lines and not lines[end_line].strip():
                end_line -= 1
            if end_line > start_line:
                ranges.append(
                    lsp.FoldingRange(
                        start_line=start_line,
                        end_line=end_line,
                        kind=lsp.FoldingRangeKind.Region,
                    )
                )
        return ranges

    def definition_in_patches_txt(
        self,
        source: str,
        file_path: str,
        position: lsp.Position,
    ) -> list[lsp.Location]:
        del file_path
        smap = SourceMap(source)
        parsed = parse_patches_document(source, source_map=smap)
        offset = smap.from_position(position.line, position.character)
        roots = self._authorized_roots()

        for entry in parsed.entries:
            if not (entry.line_span.start <= offset <= entry.line_span.end):
                continue
            if entry.is_inline:
                dotted = _dotted_symbol_at_offset(source, entry.span.start, entry.span.end, offset)
                if not dotted:
                    return []
                resolved = self._inspector.resolve_indexed(dotted)
                if not (resolved and resolved.get("found")):
                    resolved = self._inspector.resolve_symbol(dotted)
                target_path = resolved.get("file_path") if resolved and resolved.get("found") else None
                if not target_path:
                    return []
                target_line = int(resolved.get("line") or 1)
                loc = _location(target_path, target_line, 0)
                return [loc] if loc is not None else []
            if not entry.module_identity:
                return []
            resolved = self._inspector.resolve_indexed(entry.module_identity)
            if not (resolved and resolved.get("found")):
                resolved = self._inspector.resolve_symbol(entry.module_identity)
            mod_path = resolved.get("file_path") if resolved and resolved.get("found") else None
            if not mod_path:
                return []
            exec_line = _find_top_level_execute_line(mod_path, roots)
            loc = _location(mod_path, exec_line if exec_line is not None else 1, 0)
            return [loc] if loc is not None else []
        return []

    # ------------------------------------------------------------------
    # F039: Bidirectional Hook Navigation
    # ------------------------------------------------------------------

    def find_hook_registrations_for_target(self, dotted_target: str) -> list[lsp.Location]:
        """Find all `hooks.py` registrations pointing to *dotted_target*."""
        pass
        hooks = evaluate_bench_hooks(self._engine)
        locations: list[lsp.Location] = []
        seen: set[tuple[str, int]] = set()

        def _add(file_path: str | None, line: int) -> None:
            if not file_path:
                return
            key = (os.path.normcase(file_path), line)
            if key in seen:
                return
            seen.add(key)
            loc = _location(file_path, line, 0)
            if loc is not None:
                locations.append(loc)

        for event_map in hooks.doc_events.values():
            for entries in event_map.values():
                for entry in entries:
                    if entry.target == dotted_target:
                        _add(entry.file_path, entry.line)
        for entries in hooks.scheduler_events.values():
            for entry in entries:
                if entry.target == dotted_target:
                    _add(entry.file_path, entry.line)
        for orig_key, chain in hooks.override_whitelisted_methods.items():
            for entry in chain.entries:
                if orig_key == dotted_target or entry.target == dotted_target:
                    _add(entry.file_path, entry.line)
        for chain in hooks.override_doctype_class.values():
            for entry in chain.entries:
                if entry.target == dotted_target:
                    _add(entry.file_path, entry.line)
        return locations

    # ------------------------------------------------------------------
    # F040: JS Whitelisted Endpoint Navigation (Original + Override)
    # ------------------------------------------------------------------

    def resolve_endpoint_targets(self, dotted_method: str) -> list[EndpointTarget]:
        """Resolve original and override definitions for a dotted Frappe API endpoint."""
        pass
        targets: list[EndpointTarget] = []

        orig = self._inspector.resolve_indexed(dotted_method)
        if orig and orig.get("found") and orig.get("file_path"):
            targets.append(
                EndpointTarget(
                    dotted_path=dotted_method,
                    role="original",
                    file_path=orig["file_path"],
                    line=int(orig.get("line", 1)),
                    is_whitelisted=bool(orig.get("is_whitelisted", False)),
                    allow_guest=bool(orig.get("allow_guest", False)),
                    app_name=self._engine.get_app_for_path(orig["file_path"]),
                    signature=orig.get("signature"),
                )
            )

        hooks = evaluate_bench_hooks(self._engine)
        chain = hooks.override_whitelisted_methods.get(dotted_method)
        if chain is not None:
            for entry in chain.entries:
                ovr_res = self._inspector.resolve_indexed(entry.target)
                if ovr_res and ovr_res.get("found") and ovr_res.get("file_path"):
                    targets.append(
                        EndpointTarget(
                            dotted_path=entry.target,
                            role="override",
                            file_path=ovr_res["file_path"],
                            line=int(ovr_res.get("line", 1)),
                            is_whitelisted=bool(ovr_res.get("is_whitelisted", False)),
                            allow_guest=bool(ovr_res.get("allow_guest", False)),
                            app_name=entry.app_name
                            or self._engine.get_app_for_path(ovr_res["file_path"]),
                            signature=ovr_res.get("signature"),
                        )
                    )
        return targets

    # ------------------------------------------------------------------
    # F041: Bidirectional DocType & Field References
    # ------------------------------------------------------------------

    def _find_json_field_location(self, json_path: str, fieldname: str) -> lsp.Location | None:
        roots = self._authorized_roots()
        try:
            text = safe_read_text(json_path, roots)
        except Exception:
            return None
        if not text:
            return None
        smap = SourceMap(text)
        doc = parse_json_document(text, source_map=smap)
        if doc.errors or not isinstance(doc.root, JsonObject):
            return None
        fields_node = doc.root.get("fields")
        if not isinstance(fields_node, JsonArray):
            return None
        for elem in fields_node.elements:
            if not isinstance(elem, JsonObject):
                continue
            fn = elem.get("fieldname")
            if isinstance(fn, JsonString) and fn.value == fieldname:
                start_line, start_col = smap.to_position(fn.span.start)
                end_line, end_col = smap.to_position(fn.span.end)
                target_uri = uris.from_fs_path(json_path)
                if target_uri:
                    return lsp.Location(
                        uri=target_uri,
                        range=lsp.Range(
                            start=lsp.Position(line=start_line, character=start_col),
                            end=lsp.Position(line=end_line, character=end_col),
                        ),
                    )
        return None

    def find_field_definition(self, doctype: str, fieldname: str) -> lsp.Location | None:
        """Resolve the exact field definition span in the owner DocType JSON."""
        dt = self._engine.get_doctype(doctype)
        if dt is None or not dt.json_path:
            return None
        return self._find_json_field_location(dt.json_path, fieldname)

    def find_doctype_references(self, doctype: str) -> ReferenceReport:
        """Find proven and uncertain references to *doctype* across the workspace."""
        proven: list[lsp.Location] = []
        uncertain: list[lsp.Location] = []
        seen: set[tuple[str, int, int]] = set()

        def _append(bucket: list[lsp.Location], loc: lsp.Location | None) -> None:
            if loc is None:
                return
            key = (loc.uri, loc.range.start.line, loc.range.start.character)
            if key not in seen:
                seen.add(key)
                bucket.append(loc)

        # 1. DocType definition itself
        dt = self._engine.get_doctype(doctype)
        if dt is not None and dt.json_path:
            _append(proven, _location(dt.json_path, 1, 0))

        # 2. Non-hook usages (py, js, schema, custom, reports) via shared codelens_service
        from frappe_vscode.codelens_service import collect_doctype_non_hook_usages

        usage_summary = collect_doctype_non_hook_usages(self._engine, doctype)
        for role_locs in usage_summary["locations"].values():
            for entry in role_locs:
                _append(proven, _location(entry["file"], max(1, int(entry.get("line", 1)))))

        # 3. Hooks referencing this DocType
        hooks = evaluate_bench_hooks(self._engine)
        if doctype in hooks.doc_events:
            for entries in hooks.doc_events[doctype].values():
                for entry in entries:
                    _append(proven, _location(entry.file_path, entry.line))
        if doctype in hooks.override_doctype_class:
            for entry in hooks.override_doctype_class[doctype].entries:
                _append(proven, _location(entry.file_path, entry.line))

        return ReferenceReport(
            target_kind="doctype",
            owner_doctype=doctype,
            fieldname=None,
            proven=tuple(proven),
            uncertain=tuple(uncertain),
            coverage_complete=True,
        )

    def find_field_references(self, doctype: str, fieldname: str) -> ReferenceReport:
        """Find owner-scoped proven and uncertain references to *doctype*.*fieldname*."""
        proven: list[lsp.Location] = []
        uncertain: list[lsp.Location] = []
        seen: set[tuple[str, int, int]] = set()

        def _append(bucket: list[lsp.Location], loc: lsp.Location | None) -> None:
            if loc is None:
                return
            key = (loc.uri, loc.range.start.line, loc.range.start.character)
            if key not in seen:
                seen.add(key)
                bucket.append(loc)

        # 1. Exact JSON field definition
        dt = self._engine.get_doctype(doctype)
        if dt is not None and dt.json_path:
            _append(proven, self._find_json_field_location(dt.json_path, fieldname))

        # 2. SQLite references_and_relations for owner-scoped field key `DocType.fieldname`
        qsvc = getattr(self._engine, "query_service", None)
        if qsvc is not None:
            ref_page = qsvc.get_references("field", f"{doctype}.{fieldname}", limit=200)
            for row in ref_page.items:
                loc = _location(row.file_path, max(1, int(row.line)), max(0, int(row.col)))
                if getattr(row, "confidence", "proven") == "uncertain":
                    _append(uncertain, loc)
                else:
                    _append(proven, loc)

        # 3. Reuse FrappeEngine.find_field_usages across schema, Python, JS, and Reports
        usage_res = self._engine.find_field_usages(doctype, fieldname, limit=200)
        for item in usage_res.get("usages") or ():
            fpath = item.get("file") or item.get("file_path")
            if not fpath:
                continue
            line_no = int(item.get("line") or 1)
            col_no = int(item.get("col") or 0)
            loc = _location(fpath, line_no, col_no)
            if item.get("confidence") == "uncertain":
                _append(uncertain, loc)
            else:
                _append(proven, loc)

        return ReferenceReport(
            target_kind="field",
            owner_doctype=doctype,
            fieldname=fieldname,
            proven=tuple(proven),
            uncertain=tuple(uncertain),
            coverage_complete=True,
        )

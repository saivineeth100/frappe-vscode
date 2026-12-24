"""Request-local Python fact provider backed by shared Parso CST (C08)."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Any

from ...models import PythonFileAnalysis
from ...parso_analyzer import analyze_python
from ...python_source import PythonSource, python_source
from ...registry import DEFAULT_REGISTRY, VersionedRegistry
from ..models import FactIssue, FactResult, FactStatus
from ...spans import SourceMap, SourceMapError, SourceSpan
from .comments import CommentFact, extract_python_comments
from .translations import TranslationCallFact


@dataclass(frozen=True, slots=True)
class PythonFacts:
    """Immutable request-local Python structural facts built from one Parso parse."""

    source: PythonSource
    analysis: PythonFileAnalysis
    source_map: SourceMap
    comments: tuple[CommentFact, ...]
    translations: tuple[TranslationCallFact, ...]


def _parso_node_span(smap: SourceMap, node: Any) -> SourceSpan | None:
    try:
        start_cp = smap.from_python_pos(node.start_pos[0], node.start_pos[1])
        end_cp = smap.from_python_pos(node.end_pos[0], node.end_pos[1])
        return smap.span(start_cp, end_cp)
    except (AttributeError, SourceMapError):
        return None


def _extract_python_translations(tree: Any, smap: SourceMap) -> tuple[TranslationCallFact, ...]:
    """Walk Parso CST to extract ``_(...)`` / ``frappe._(...)`` calls with exact spans."""
    calls: list[TranslationCallFact] = []

    def _visit(node: Any) -> None:
        if getattr(node, "type", None) == "atom_expr":
            children = getattr(node, "children", ())
            if len(children) >= 2:
                callee_name: str | None = None
                call_trailer: Any = None
                first = children[0]
                if getattr(first, "type", None) == "name" and first.value == "_":
                    if getattr(children[1], "type", None) == "trailer" and children[1].children[0] == "(":
                        callee_name = "_"
                        call_trailer = children[1]
                elif (
                    len(children) >= 3
                    and getattr(first, "type", None) == "name"
                    and first.value == "frappe"
                    and getattr(children[1], "type", None) == "trailer"
                    and len(children[1].children) == 2
                    and children[1].children[1].value == "_"
                    and getattr(children[2], "type", None) == "trailer"
                    and children[2].children[0] == "("
                ):
                    callee_name = "frappe._"
                    call_trailer = children[2]

                if callee_name is not None and call_trailer is not None:
                    span = _parso_node_span(smap, node)
                    if span is not None:
                        inner = call_trailer.children[1:-1]
                        args: list[Any] = []
                        if len(inner) == 1 and getattr(inner[0], "type", None) == "arglist":
                            args = [c for c in inner[0].children if getattr(c, "value", None) != ","]
                        elif inner:
                            args = list(inner)

                        first_span: SourceSpan | None = None
                        first_val: str | None = None
                        is_fstring = False
                        is_concat = False
                        has_inner_fmt = False
                        if args:
                            arg0 = args[0]
                            first_span = _parso_node_span(smap, arg0)
                            atype = getattr(arg0, "type", None)
                            if atype == "fstring":
                                is_fstring = True
                            elif atype == "string":
                                try:
                                    lit = ast.literal_eval(arg0.value)
                                    if isinstance(lit, str):
                                        first_val = lit
                                except (SyntaxError, ValueError):
                                    pass
                            elif atype == "arith_expr":
                                is_concat = True
                            elif atype == "term":
                                has_inner_fmt = True
                            elif atype == "atom_expr" and ".format" in arg0.get_code():
                                has_inner_fmt = True

                        calls.append(
                            TranslationCallFact(
                                language="python",
                                callee=callee_name,
                                span=span,
                                arg_count=len(args),
                                first_arg_span=first_span,
                                first_arg_value=first_val,
                                is_fstring=is_fstring,
                                is_concatenated=is_concat,
                                has_inner_format=has_inner_fmt,
                            )
                        )

        for child in getattr(node, "children", ()):
            _visit(child)

    _visit(tree)
    return tuple(calls)


def build_python_facts(
    code: str,
    file_path: str,
    smap: SourceMap,
    *,
    registry: VersionedRegistry | None = None,
    py_version: tuple[int, int] = (3, 12),
) -> FactResult[PythonFacts]:
    """Prepare shared Parso-backed :class:`PythonFacts` once per request."""
    reg = registry or DEFAULT_REGISTRY
    src = python_source(code, py_version)
    analysis = analyze_python(code, file_path=file_path, py_version=py_version, registry=reg)
    comments = extract_python_comments(code, smap)
    translations = _extract_python_translations(src.tree, smap)
    facts = PythonFacts(
        source=src,
        analysis=analysis,
        source_map=smap,
        comments=comments,
        translations=translations,
    )
    if analysis.syntax_errors:
        issues = tuple(
            FactIssue(reason="python_syntax_error", span=None) for _ in analysis.syntax_errors
        )
        return FactResult(status=FactStatus.PARTIAL, value=facts, issues=issues)
    return FactResult(status=FactStatus.COMPLETE, value=facts)

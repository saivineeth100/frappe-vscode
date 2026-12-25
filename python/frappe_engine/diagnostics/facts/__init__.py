"""Request-local memoized fact provider registry and DAG (component C08)."""

from __future__ import annotations

from enum import Enum
import pathlib
from typing import Any

from ...models import AnalysisSource, SourceLanguage
from ...patches import parse_patches_document
from ...registry import DEFAULT_REGISTRY, VersionedRegistry
from ..models import FactIssue, FactResult, FactStatus
from ...spans import SourceMap, SourceMapError
from .comments import CommentFact
from .hooks import build_hook_facts
from .javascript import build_embedded_js_facts, build_javascript_facts
from .json import parse_json_document
from .python import build_python_facts
from .translations import TranslationCallFact, TranslationFacts


class Capability(str, Enum):
    """Closed 9-capability DAG shared across all diagnostic rules and fact providers."""

    SOURCE_MAP = "SOURCE_MAP"
    PYTHON = "PYTHON"
    JAVASCRIPT = "JAVASCRIPT"
    JSON = "JSON"
    EMBEDDED_JS = "EMBEDDED_JS"
    PATCHES = "PATCHES"
    HOOKS = "HOOKS"
    TRANSLATIONS = "TRANSLATIONS"
    COMMENTS = "COMMENTS"


class FactCycleError(RuntimeError):
    """Raised if a fact provider attempts to recursively depend on itself."""


class FactStore:
    """Request-local memoized fact provider DAG for one captured :class:`AnalysisSource`.

    Computes each capability at most once per request (including ``PARTIAL``,
    ``UNAVAILABLE``, and ``NOT_APPLICABLE`` outcomes) and enforces acyclic
    dependency resolution.
    """

    def __init__(
        self,
        source: AnalysisSource,
        *,
        registry: VersionedRegistry | None = None,
        py_version: tuple[int, int] = (3, 12),
    ) -> None:
        self._source = source
        self._registry = registry or DEFAULT_REGISTRY
        self._py_version = py_version
        self._cache: dict[Capability, FactResult[Any]] = {}
        self._in_progress: set[Capability] = set()

    @property
    def source(self) -> AnalysisSource:
        return self._source

    def get(self, capability: Capability) -> FactResult[Any]:
        """Return the memoized :class:`FactResult` for *capability*."""
        cached = self._cache.get(capability)
        if cached is not None:
            return cached
        if capability in self._in_progress:
            raise FactCycleError(f"Cyclic fact provider request for {capability.value}")

        self._in_progress.add(capability)
        try:
            result = self._compute(capability)
        finally:
            self._in_progress.discard(capability)

        self._cache[capability] = result
        return result

    def _compute(self, capability: Capability) -> FactResult[Any]:
        lang = self._source.language
        text = self._source.text
        file_path = self._source.canonical_path or "<memory>"

        if capability is Capability.SOURCE_MAP:
            try:
                return FactResult(status=FactStatus.COMPLETE, value=SourceMap(text))
            except SourceMapError as exc:
                return FactResult(
                    status=FactStatus.UNAVAILABLE,
                    value=None,
                    issues=(FactIssue(reason=f"invalid_source_text: {exc}", span=None),),
                )

        smap_res = self.get(Capability.SOURCE_MAP)
        if smap_res.value is None:
            return FactResult(status=FactStatus.UNAVAILABLE, value=None, issues=smap_res.issues)
        smap: SourceMap = smap_res.value

        if capability is Capability.PYTHON:
            if lang is not SourceLanguage.PYTHON:
                return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)
            return build_python_facts(
                text, file_path, smap, registry=self._registry, py_version=self._py_version
            )

        if capability is Capability.JAVASCRIPT:
            if lang is not SourceLanguage.JAVASCRIPT:
                return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)
            return build_javascript_facts(text, file_path, smap, registry=self._registry)

        if capability is Capability.JSON:
            if lang is not SourceLanguage.JSON:
                return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)
            doc = parse_json_document(text, source_map=smap)
            if doc.errors:
                issues = tuple(FactIssue(reason=err.kind, span=err.span) for err in doc.errors)
                return FactResult(status=FactStatus.PARTIAL, value=doc, issues=issues)
            return FactResult(status=FactStatus.COMPLETE, value=doc)

        if capability is Capability.EMBEDDED_JS:
            if lang is not SourceLanguage.JSON:
                return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)
            json_res = self.get(Capability.JSON)
            if json_res.value is None:
                return FactResult(status=FactStatus.UNAVAILABLE, value=None, issues=json_res.issues)
            return build_embedded_js_facts(json_res.value, file_path, registry=self._registry)

        if capability is Capability.PATCHES:
            if lang is not SourceLanguage.PATCHES:
                return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)
            pdoc = parse_patches_document(text, source_map=smap)
            if pdoc.issues:
                issues = tuple(FactIssue(reason=i.reason, span=i.span) for i in pdoc.issues)
                return FactResult(status=FactStatus.PARTIAL, value=pdoc, issues=issues)
            return FactResult(status=FactStatus.COMPLETE, value=pdoc)

        if capability is Capability.HOOKS:
            if lang is not SourceLanguage.PYTHON:
                return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)
            if self._source.canonical_path and pathlib.Path(self._source.canonical_path).name != "hooks.py":
                return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)
            # Ensure PYTHON parse is memoized and propagate syntax/availability status.
            py_res = self.get(Capability.PYTHON)
            if py_res.status is FactStatus.UNAVAILABLE:
                return FactResult(status=FactStatus.UNAVAILABLE, value=None, issues=py_res.issues)
            return build_hook_facts(
                text,
                self._source.canonical_path,
                registry=self._registry,
                python_issues=py_res.issues if py_res.status is FactStatus.PARTIAL else (),
            )

        if capability is Capability.TRANSLATIONS:
            if lang is SourceLanguage.PYTHON:
                py_res = self.get(Capability.PYTHON)
                if py_res.value is None:
                    return FactResult(status=py_res.status, value=None, issues=py_res.issues)
                return FactResult(
                    status=py_res.status,
                    value=TranslationFacts(calls=py_res.value.translations),
                    issues=py_res.issues,
                )
            if lang is SourceLanguage.JAVASCRIPT:
                js_res = self.get(Capability.JAVASCRIPT)
                if js_res.value is None:
                    return FactResult(status=js_res.status, value=None, issues=js_res.issues)
                calls = tuple(
                    TranslationCallFact(
                        language="javascript",
                        callee=t.callee,
                        span=t.span,
                        arg_count=t.arg_count,
                        first_arg_span=t.first_arg_span,
                        first_arg_value=t.first_arg_value,
                    )
                    for t in js_res.value.scan.translations
                )
                return FactResult(
                    status=js_res.status,
                    value=TranslationFacts(calls=calls),
                    issues=js_res.issues,
                )
            if lang is SourceLanguage.JSON:
                emb_res = self.get(Capability.EMBEDDED_JS)
                if emb_res.value is None:
                    return FactResult(status=emb_res.status, value=None, issues=emb_res.issues)
                emb_calls: list[TranslationCallFact] = []
                for unit, scan in zip(emb_res.value.units, emb_res.value.scans):
                    offset_adj = 1 if unit.mode == "expression" else 0
                    for t in scan.translations:
                        start_cp = max(0, t.span.start - offset_adj)
                        end_cp = max(start_cp, min(len(unit.code), t.span.end - offset_adj))
                        emb_calls.append(
                            TranslationCallFact(
                                language="embedded_js",
                                callee=t.callee,
                                span=unit.to_host_span(start_cp, end_cp),
                                arg_count=t.arg_count,
                                first_arg_value=t.first_arg_value,
                            )
                        )
                return FactResult(
                    status=emb_res.status,
                    value=TranslationFacts(calls=tuple(emb_calls)),
                    issues=emb_res.issues,
                )
            return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)

        if capability is Capability.COMMENTS:
            if lang is SourceLanguage.PYTHON:
                py_res = self.get(Capability.PYTHON)
                if py_res.value is None:
                    return FactResult(status=py_res.status, value=None, issues=py_res.issues)
                return FactResult(status=py_res.status, value=py_res.value.comments, issues=py_res.issues)
            if lang is SourceLanguage.JAVASCRIPT:
                js_res = self.get(Capability.JAVASCRIPT)
                if js_res.value is None:
                    return FactResult(status=js_res.status, value=None, issues=js_res.issues)
                comments = tuple(
                    CommentFact(span=c.span, text=c.text, is_block=c.is_block)
                    for c in js_res.value.scan.comments
                )
                return FactResult(status=js_res.status, value=comments, issues=js_res.issues)
            if lang is SourceLanguage.PATCHES:
                p_res = self.get(Capability.PATCHES)
                if p_res.value is None:
                    return FactResult(status=p_res.status, value=None, issues=p_res.issues)
                comments = tuple(
                    CommentFact(span=c.span, text=c.text, is_block=False)
                    for c in p_res.value.comments
                )
                return FactResult(status=p_res.status, value=comments, issues=p_res.issues)
            if lang is SourceLanguage.JSON:
                # Strict RFC 8259 JSON has no host comments.
                return FactResult(status=FactStatus.COMPLETE, value=())
            return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)

        return FactResult(status=FactStatus.NOT_APPLICABLE, value=None)


__all__ = ["Capability", "FactCycleError", "FactStore"]

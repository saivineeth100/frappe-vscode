"""Request-local JavaScript and embedded-JS fact providers backed by Tree-sitter (C08)."""

from __future__ import annotations

from dataclasses import dataclass

from ...js_analyzer import JSScan, scan_js
from ...registry import DEFAULT_REGISTRY, VersionedRegistry
from ..models import FactIssue, FactResult, FactStatus
from ...spans import SourceMap
from .json import EmbeddedJsUnit, JsonDocument, extract_embedded_js_units


@dataclass(frozen=True, slots=True)
class JavaScriptFacts:
    """Immutable request-local JavaScript facts projected from one Tree-sitter ``JSScan``."""

    scan: JSScan
    source_map: SourceMap


@dataclass(frozen=True, slots=True)
class EmbeddedJsFacts:
    """Immutable collection of verified embedded JS units and their Tree-sitter scans."""

    units: tuple[EmbeddedJsUnit, ...]
    scans: tuple[JSScan, ...]


def build_javascript_facts(
    code: str,
    file_path: str,
    smap: SourceMap,
    *,
    registry: VersionedRegistry | None = None,
) -> FactResult[JavaScriptFacts]:
    """Prepare Tree-sitter-backed :class:`JavaScriptFacts`, propagating unavailable/partial states."""
    reg = registry or DEFAULT_REGISTRY
    scan = scan_js(code, file_path=file_path, registry=reg)
    if scan.status == "unavailable":
        return FactResult(
            status=FactStatus.UNAVAILABLE,
            value=None,
            issues=(FactIssue(reason=scan.unavailable_reason or "js_parser_unavailable", span=None),),
        )
    facts = JavaScriptFacts(scan=scan, source_map=smap)
    if scan.status == "partial":
        issues = tuple(
            FactIssue(reason="js_syntax_error", span=None) for _ in scan.analysis.syntax_errors
        )
        return FactResult(status=FactStatus.PARTIAL, value=facts, issues=issues)
    return FactResult(status=FactStatus.COMPLETE, value=facts)


def build_embedded_js_facts(
    doc: JsonDocument,
    file_path: str,
    *,
    registry: VersionedRegistry | None = None,
) -> FactResult[EmbeddedJsFacts]:
    """Extract and parse verified embedded JS units from a parsed :class:`JsonDocument`."""
    if doc.errors or doc.root is None:
        return FactResult(
            status=FactStatus.UNAVAILABLE,
            value=None,
            issues=(FactIssue(reason="invalid_host_json", span=None),),
        )
    units = extract_embedded_js_units(doc)
    if not units:
        return FactResult(status=FactStatus.COMPLETE, value=EmbeddedJsFacts(units=(), scans=()))

    reg = registry or DEFAULT_REGISTRY
    scans: list[JSScan] = []
    issues: list[FactIssue] = []
    any_partial = False

    for unit in units:
        # Expression-mode units are wrapped for parsing without altering host span mapping.
        parse_text = f"({unit.code})" if unit.mode == "expression" else unit.code
        scan = scan_js(parse_text, file_path=file_path, registry=reg)
        if scan.status == "unavailable":
            return FactResult(
                status=FactStatus.UNAVAILABLE,
                value=None,
                issues=(
                    FactIssue(
                        reason=scan.unavailable_reason or "js_parser_unavailable",
                        span=unit.host_string.span,
                    ),
                ),
            )
        if scan.status == "partial":
            any_partial = True
            issues.append(FactIssue(reason="embedded_js_syntax_error", span=unit.host_string.span))
        scans.append(scan)

    result = EmbeddedJsFacts(units=units, scans=tuple(scans))
    status = FactStatus.PARTIAL if any_partial else FactStatus.COMPLETE
    return FactResult(status=status, value=result, issues=tuple(issues))

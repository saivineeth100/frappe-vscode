"""Request-local hooks.py fact provider reusing shared static hook evaluator (C08)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import pathlib
from types import MappingProxyType
from typing import Any

from ...hooks_evaluator import evaluate_hooks_text
from ...models import OpaqueHookValue
from ...registry import DEFAULT_REGISTRY, VersionedRegistry
from ..models import FactIssue, FactResult, FactStatus


@dataclass(frozen=True, slots=True)
class HookFacts:
    """Immutable hooks.py static evaluation facts with opaque-expression markers."""

    values: Mapping[str, Any]
    opaque: tuple[OpaqueHookValue, ...]
    file_path: str
    app_name: str


def _infer_app_name(file_path: str | None) -> str:
    if not file_path:
        return "<snippet>"
    p = pathlib.Path(file_path)
    return p.parent.name or "<app>"


def build_hook_facts(
    code: str,
    file_path: str | None,
    *,
    registry: VersionedRegistry | None = None,
    python_issues: tuple[FactIssue, ...] = (),
) -> FactResult[HookFacts]:
    """Evaluate a verified ``hooks.py`` source statically without executing code."""
    reg = registry or DEFAULT_REGISTRY
    app_name = _infer_app_name(file_path)
    target_path = file_path or "<hooks.py>"
    values, opaque = evaluate_hooks_text(
        code,
        app_name=app_name,
        file_path=target_path,
        include_all=True,
        registry=reg,
    )
    status = FactStatus.PARTIAL if python_issues else FactStatus.COMPLETE
    return FactResult(
        status=status,
        value=HookFacts(
            values=MappingProxyType(values),
            opaque=tuple(opaque),
            file_path=target_path,
            app_name=app_name,
        ),
        issues=python_issues,
    )

"""Cross-language translation call facts for Python ``_()`` and JS ``__()`` (C08)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ...spans import SourceSpan


@dataclass(frozen=True, slots=True)
class TranslationCallFact:
    """Normalized translation invocation across Python, JavaScript, and embedded JS."""

    language: Literal["python", "javascript", "embedded_js"]
    callee: str
    span: SourceSpan
    arg_count: int
    first_arg_span: SourceSpan | None = None
    first_arg_value: str | None = None
    is_fstring: bool = False
    is_concatenated: bool = False
    has_inner_format: bool = False


@dataclass(frozen=True, slots=True)
class TranslationFacts:
    """Immutable collection of translation calls extracted for one source."""

    calls: tuple[TranslationCallFact, ...]

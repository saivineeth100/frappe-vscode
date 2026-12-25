"""Source Translation Catalogue Tooling (F079, C26).

Parses quoted 2-column and 3-column Frappe app translation CSV files preserving
provenance, multiline values, context, and duplicates (never guessing effective winners).
Validates placeholder identity and multiplicity on proposed translation diffs.
"""

from __future__ import annotations

from collections import Counter
import csv
from dataclasses import dataclass
import io
import re
from typing import Sequence

from .security import safe_read_text

_PLACEHOLDER_RE = re.compile(
    r"(\{[A-Za-z0-9_.\[\]]*\}|%\([A-Za-z0-9_]+\)[#0\- +]?(?:\d+|\*)?(?:\.(?:\d+|\*))?[diouxXeEfFgGcrsa]|%[#0\- +]?(?:\d+|\*)?(?:\.(?:\d+|\*))?[diouxXeEfFgGcrsa])"
)


@dataclass(frozen=True, slots=True)
class TranslationEntry:
    """Single row from an app translation CSV file with full provenance."""

    file_path: str
    line: int
    language: str
    app_name: str
    source_text: str
    translated_text: str
    context: str | None = None
    is_duplicate: bool = False


@dataclass(frozen=True, slots=True)
class PlaceholderValidationResult:
    valid: bool
    missing_placeholders: tuple[str, ...] = ()
    extra_placeholders: tuple[str, ...] = ()


def parse_translation_csv(
    file_path: str,
    *,
    authorized_roots: Sequence[str],
    language: str,
    app_name: str,
) -> tuple[TranslationEntry, ...]:
    """Parse a Frappe 2/3-column translation CSV preserving provenance and duplicates."""
    text = safe_read_text(file_path, authorized_roots)
    reader = csv.reader(io.StringIO(text, newline=""))
    entries: list[TranslationEntry] = []
    seen_keys: set[tuple[str, str | None]] = set()

    # Track approximate starting 1-based line number even across multiline CSV rows
    raw_lines = text.splitlines()
    approx_line = 1
    for row in reader:
        if not row or len(row) < 2:
            approx_line += 1
            continue
        src = row[0]
        translated = row[1]
        ctx = row[2] if len(row) >= 3 and row[2] != "" else None
        key = (src, ctx)
        is_dup = key in seen_keys
        seen_keys.add(key)
        entries.append(
            TranslationEntry(
                file_path=file_path,
                line=min(approx_line, max(1, len(raw_lines))),
                language=language,
                app_name=app_name,
                source_text=src,
                translated_text=translated,
                context=ctx,
                is_duplicate=is_dup,
            )
        )
        # Advance by number of embedded newlines in this record + 1
        newline_span = max(
            src.count("\n"),
            translated.count("\n"),
            (ctx.count("\n") if ctx else 0),
        )
        approx_line += newline_span + 1
    return tuple(entries)


def lookup_translation_entries(
    entries: Sequence[TranslationEntry],
    source_text: str,
    *,
    context: str | None = None,
) -> tuple[TranslationEntry, ...]:
    """Return all matching catalogue entries without collapsing duplicates or guessing winners."""
    return tuple(
        e
        for e in entries
        if e.source_text == source_text and (context is None or e.context == context)
    )


def extract_placeholders(text: str) -> Counter[str]:
    """Extract format placeholders (`{0}`, `{name}`, `%(k)s`, `%s`) with multiplicity."""
    # Ignore escaped literal braces `{{` / `}}` and `%%`
    cleaned = text.replace("{{", "").replace("}}", "").replace("%%", "")
    return Counter(_PLACEHOLDER_RE.findall(cleaned))


def validate_translation_placeholders(
    source_text: str, proposed_translation: str
) -> PlaceholderValidationResult:
    """Validate that *proposed_translation* preserves exact placeholder identity & multiplicity."""
    src_counts = extract_placeholders(source_text)
    dst_counts = extract_placeholders(proposed_translation)
    missing: list[str] = []
    extra: list[str] = []
    for ph, count in src_counts.items():
        if dst_counts[ph] < count:
            missing.append(ph)
    for ph, count in dst_counts.items():
        if src_counts[ph] < count:
            extra.append(ph)
    return PlaceholderValidationResult(
        valid=(not missing and not extra),
        missing_placeholders=tuple(sorted(missing)),
        extra_placeholders=tuple(sorted(extra)),
    )

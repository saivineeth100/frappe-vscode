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


# ---------------------------------------------------------------------------
# F077: Report Source Explorer & Coding Assistance (C26)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ReportFilterDef:
    """Statically extracted literal filter entry from a Frappe Report JS file."""

    fieldname: str
    fieldtype: str | None = None
    label: str | None = None
    options: str | None = None
    reqd: bool = False


@dataclass(frozen=True, slots=True)
class ReportSourceDetail:
    """Read-only static metadata and linked source files for a Frappe Report."""

    name: str
    module: str
    report_type: str
    ref_doctype: str | None
    json_path: str
    py_path: str | None
    js_path: str | None
    sql_path: str | None
    js_filters: tuple[ReportFilterDef, ...] = ()
    is_standard: bool = False
    disabled: bool = False


_JS_FILTER_OBJ_RE = re.compile(r"\{([^{}]*fieldname\s*:[^{}]*)\}", re.DOTALL)
_JS_STR_PROP_RE = re.compile(
    r"(?:[\"']?(\w+)[\"']?)\s*:\s*(?:__\(\s*)?[\"']([^\"']+)[\"']\s*\)?"
)
_JS_REQD_RE = re.compile(r"(?:[\"']?reqd[\"']?)\s*:\s*(1|true)", re.IGNORECASE)


def _extract_js_report_filters(js_text: str) -> tuple[ReportFilterDef, ...]:
    filters: list[ReportFilterDef] = []
    for match in _JS_FILTER_OBJ_RE.finditer(js_text):
        body = match.group(1)
        props: dict[str, str] = {}
        for pm in _JS_STR_PROP_RE.finditer(body):
            props[pm.group(1)] = pm.group(2)
        fieldname = props.get("fieldname")
        if not fieldname:
            continue
        filters.append(
            ReportFilterDef(
                fieldname=fieldname,
                fieldtype=props.get("fieldtype"),
                label=props.get("label"),
                options=props.get("options"),
                reqd=bool(_JS_REQD_RE.search(body)),
            )
        )
    return tuple(filters)


def inspect_report_source(
    report_json_path: str,
    *,
    authorized_roots: Sequence[str],
) -> ReportSourceDetail | None:
    """Inspect a Frappe Report `.json` and its linked `.py`/`.js`/`.sql` files statically."""
    import json
    import os

    try:
        raw_text = safe_read_text(report_json_path, authorized_roots)
        data = json.loads(raw_text)
    except Exception:
        return None
    if not isinstance(data, dict) or data.get("doctype") != "Report":
        return None
    name = str(data.get("name") or "").strip()
    if not name:
        return None

    base, _ = os.path.splitext(report_json_path)
    py_cand = base + ".py"
    js_cand = base + ".js"
    sql_cand = base + ".sql"
    py_path = py_cand if os.path.isfile(py_cand) else None
    js_path = js_cand if os.path.isfile(js_cand) else None
    sql_path = sql_cand if os.path.isfile(sql_cand) else None

    js_filters: tuple[ReportFilterDef, ...] = ()
    if js_path is not None:
        try:
            js_text = safe_read_text(js_path, authorized_roots)
            js_filters = _extract_js_report_filters(js_text)
        except Exception:
            js_filters = ()

    return ReportSourceDetail(
        name=name,
        module=str(data.get("module") or ""),
        report_type=str(data.get("report_type") or "Report"),
        ref_doctype=str(data.get("ref_doctype")) if data.get("ref_doctype") else None,
        json_path=report_json_path,
        py_path=py_path,
        js_path=js_path,
        sql_path=sql_path,
        js_filters=js_filters,
        is_standard=str(data.get("is_standard") or "").lower() in ("yes", "1", "true"),
        disabled=bool(data.get("disabled", False)),
    )


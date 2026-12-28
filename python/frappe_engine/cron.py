"""Pure-stdlib 5-field cron expression validator, describer, and next-run previewer.

Matches Frappe's ``croniter`` 5-field syntax (``minute hour day-of-month month day-of-week``)
for ``scheduler_events["cron"]`` entries in ``hooks.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import re

_FIELD_NAMES = ("minute", "hour", "day of month", "month", "day of week")
_FIELD_LABELS = ("Minute", "Hour", "Day (month)", "Month", "Day (week)")
_FIELD_RANGES: tuple[tuple[int, int], ...] = (
    (0, 59),
    (0, 23),
    (1, 31),
    (1, 12),
    (0, 7),
)
_FIELD_RANGE_TEXT = ("0–59", "0–23", "1–31", "1–12", "0–7 (Sun–Sun)")

_MONTH_NAMES: dict[str, int] = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}
_DOW_NAMES: dict[str, int] = {
    "SUN": 0, "MON": 1, "TUE": 2, "WED": 3, "THU": 4, "FRI": 5, "SAT": 6,
}
_DOW_FULL = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
_MONTH_FULL = (
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)

_TOKEN_CHARS_RE = re.compile(r"^[0-9A-Za-z*,/\-]+$")


@dataclass(frozen=True, slots=True)
class CronPreset:
    """Common Frappe cron schedule suggestion."""

    expression: str
    description: str


CRON_PRESETS: tuple[CronPreset, ...] = (
    CronPreset("* * * * *", "Every minute"),
    CronPreset("*/5 * * * *", "Every 5 minutes"),
    CronPreset("*/10 * * * *", "Every 10 minutes"),
    CronPreset("*/15 * * * *", "Every 15 minutes"),
    CronPreset("*/30 * * * *", "Every 30 minutes"),
    CronPreset("0 * * * *", "Every hour at minute 0"),
    CronPreset("0 */2 * * *", "Every 2 hours"),
    CronPreset("0 */6 * * *", "Every 6 hours"),
    CronPreset("0 */12 * * *", "Every 12 hours"),
    CronPreset("0 0 * * *", "Every day at midnight (00:00)"),
    CronPreset("0 2 * * *", "Every day at 02:00"),
    CronPreset("0 9 * * 1-5", "Every weekday (Mon–Fri) at 09:00"),
    CronPreset("0 0 * * 0", "Every Sunday at midnight (00:00)"),
    CronPreset("0 0 1 * *", "On day 1 of every month at 00:00"),
    CronPreset("0 0 1 1 *", "Every year on January 1 at 00:00"),
)


@dataclass(frozen=True, slots=True)
class CronValidationResult:
    """Result of validating a 5-field cron expression."""

    valid: bool
    error: str | None = None
    fields: tuple[frozenset[int], ...] | None = None


def looks_like_cron(value: str) -> bool:
    """Return True if *value* looks like a 5-field cron expression."""
    parts = value.strip().split()
    return len(parts) == 5 and all(_TOKEN_CHARS_RE.match(p) for p in parts)


def _parse_atom(atom: str, field_idx: int) -> tuple[int | None, str | None]:
    lo, hi = _FIELD_RANGES[field_idx]
    name = _FIELD_NAMES[field_idx]
    upper = atom.upper()
    if field_idx == 3 and upper in _MONTH_NAMES:
        return _MONTH_NAMES[upper], None
    if field_idx == 4 and upper in _DOW_NAMES:
        return _DOW_NAMES[upper], None
    if not atom.isdigit():
        return None, f"Invalid {name} token `{atom}`."
    num = int(atom)
    if num < lo or num > hi:
        return None, f"{name.capitalize()} value `{num}` is out of range ({lo}–{hi})."
    return num, None


def _parse_field(field_text: str, field_idx: int) -> tuple[frozenset[int] | None, str | None]:
    lo, hi = _FIELD_RANGES[field_idx]
    name = _FIELD_NAMES[field_idx]
    values: set[int] = set()

    for part in field_text.split(","):
        if not part:
            return None, f"Empty item in {name} field `{field_text}`."
        step = 1
        base = part
        if "/" in part:
            if part.count("/") > 1:
                return None, f"Invalid step syntax `{part}` in {name} field."
            base, step_str = part.split("/", 1)
            if not step_str.isdigit() or int(step_str) < 1:
                return None, f"Invalid step `{step_str}` in {name} field (must be >= 1)."
            step = int(step_str)

        if base == "*":
            r_start, r_end = lo, (6 if field_idx == 4 else hi)
        elif "-" in base:
            if base.count("-") > 1:
                return None, f"Invalid range `{base}` in {name} field."
            left, right = base.split("-", 1)
            r_start, err = _parse_atom(left, field_idx)
            if err or r_start is None:
                return None, err
            r_end, err = _parse_atom(right, field_idx)
            if err or r_end is None:
                return None, err
            if r_start > r_end:
                return None, f"Invalid range `{base}` in {name} field (start > end)."
        else:
            val, err = _parse_atom(base, field_idx)
            if err or val is None:
                return None, err
            r_start = val
            r_end = (6 if field_idx == 4 else hi) if "/" in part else val

        for v in range(r_start, r_end + 1, step):
            values.add(0 if (field_idx == 4 and v == 7) else v)

    return frozenset(values), None


def validate_cron(expr: str) -> CronValidationResult:
    """Validate a 5-field Frappe cron expression."""
    parts = (expr or "").strip().split()
    if len(parts) != 5:
        return CronValidationResult(
            valid=False,
            error=f"Expected 5 fields (minute hour day month weekday), got {len(parts)}.",
        )
    parsed: list[frozenset[int]] = []
    for idx, part in enumerate(parts):
        vals, err = _parse_field(part, idx)
        if err or vals is None:
            return CronValidationResult(valid=False, error=err)
        parsed.append(vals)
    return CronValidationResult(valid=True, fields=tuple(parsed))


def _format_dow_part(dow: str) -> str:
    if dow == "1-5":
        return "Monday–Friday"
    if dow == "0-6" or dow == "*":
        return ""
    if "-" in dow:
        left, right = dow.split("-", 1)
        l_res, _ = _parse_atom(left, 4)
        r_res, _ = _parse_atom(right, 4)
        if l_res is not None and r_res is not None:
            return f"{_DOW_FULL[0 if l_res == 7 else l_res]}–{_DOW_FULL[0 if r_res == 7 else r_res]}"
    names: list[str] = []
    for tok in dow.split(","):
        val, _ = _parse_atom(tok, 4)
        if val is None:
            return f"weekday `{dow}`"
        names.append(_DOW_FULL[0 if val == 7 else val])
    return ", ".join(names)


def _format_month_part(mon: str) -> str:
    if mon == "*":
        return ""
    names: list[str] = []
    for tok in mon.split(","):
        val, _ = _parse_atom(tok, 3)
        if val is None:
            return f"month `{mon}`"
        names.append(_MONTH_FULL[val])
    return ", ".join(names)


def _parse_step(field: str) -> tuple[str, int] | None:
    """Return ``(start_str, step)`` for ``*/N`` or ``S/N`` fields."""
    if "/" not in field:
        return None
    base, step_str = field.split("/", 1)
    if not step_str.isdigit():
        return None
    return base, int(step_str)


def _format_every_n(unit: str, n: int) -> str:
    return f"Every {unit}" if n == 1 else f"Every {n} {unit}s"


def _format_time_12h(hour: int, minute: int = 0) -> str:
    """Format a 24-hour time with its 12-hour equivalent in brackets."""
    period = "AM" if hour < 12 else "PM"
    h12 = hour % 12 or 12
    return f"{hour:02d}:{minute:02d} ({h12}:{minute:02d} {period})"


def describe_cron(expr: str) -> str | None:
    """Return a concise human-readable description of a valid 5-field cron expression."""
    res = validate_cron(expr)
    if not res.valid:
        return None
    minute, hour, dom, mon, dow = expr.strip().split()
    all_day = dom == mon == dow == "*"

    if (minute, hour) == ("*", "*") and all_day:
        return "Every minute"

    min_step = _parse_step(minute)
    hour_step = _parse_step(hour)

    if min_step and hour == "*" and all_day:
        base, n = min_step
        if base in ("*", "0"):
            return _format_every_n("minute", n)
        if base.isdigit():
            return f"{_format_every_n('minute', n)} (starting at minute {int(base)})"

    if minute.isdigit() and hour == "*" and all_day:
        return "Every hour" if int(minute) == 0 else f"Every hour at minute {int(minute)}"

    if minute.isdigit() and hour_step and all_day:
        base, n = hour_step
        suffix = f" at minute {int(minute)}" if int(minute) else ""
        if base in ("*", "0"):
            return f"{_format_every_n('hour', n)}{suffix}"
        if base.isdigit():
            return f"{_format_every_n('hour', n)}{suffix} (starting at {_format_time_12h(int(base), 0)})"

    clauses: list[str] = []
    if minute.isdigit() and hour.isdigit():
        clauses.append(f"at {_format_time_12h(int(hour), int(minute))}")
    elif min_step and min_step[0] in ("*", "0") and hour.isdigit():
        clauses.append(
            f"{_format_every_n('minute', min_step[1]).lower()} during {_format_time_12h(int(hour), 0)}–{_format_time_12h(int(hour), 59)}"
        )
    elif min_step and min_step[0] in ("*", "0") and "-" in hour:
        left, right = hour.split("-", 1)
        if left.isdigit() and right.isdigit():
            clauses.append(
                f"{_format_every_n('minute', min_step[1]).lower()} between {_format_time_12h(int(left), 0)} and {_format_time_12h(int(right), 59)}"
            )
        else:
            clauses.append(f"{_format_every_n('minute', min_step[1]).lower()} (hour `{hour}`)")
    elif min_step and min_step[0] in ("*", "0") and hour == "*":
        clauses.append(_format_every_n("minute", min_step[1]).lower())
    elif minute.isdigit() and hour == "*":
        clauses.append(f"every hour at minute {int(minute)}")
    else:
        clauses.append(f"minute `{minute}`, hour `{hour}`")

    if dom != "*":
        clauses.append(f"on day {dom} of " + (_format_month_part(mon) if mon != "*" else "every month"))
    elif mon != "*":
        clauses.append(f"in {_format_month_part(mon)}")

    dow_text = _format_dow_part(dow)
    if dow_text:
        clauses.append(f"on {dow_text}")
    elif dom == mon == "*":
        clauses.insert(0, "Every day")

    sentence = " ".join(clauses)
    return sentence[0].upper() + sentence[1:] if sentence else expr


def next_cron_runs(
    expr: str, count: int = 3, *, start: datetime | None = None
) -> list[datetime]:
    """Compute the next *count* UTC fire times for a valid 5-field cron expression."""
    res = validate_cron(expr)
    if not res.valid or res.fields is None or count <= 0:
        return []
    minutes, hours, doms, months, dows = res.fields
    _, _, dom_raw, _, dow_raw = expr.strip().split()
    dom_any = dom_raw == "*"
    dow_any = dow_raw == "*"

    now = (start or datetime.now(timezone.utc)).astimezone(timezone.utc)
    cursor = now.replace(second=0, microsecond=0) + timedelta(minutes=1)
    end_limit = cursor + timedelta(days=366 * 4)
    results: list[datetime] = []

    while cursor < end_limit and len(results) < count:
        if cursor.month not in months:
            if cursor.month == 12:
                cursor = cursor.replace(year=cursor.year + 1, month=1, day=1, hour=0, minute=0)
            else:
                cursor = cursor.replace(month=cursor.month + 1, day=1, hour=0, minute=0)
            continue

        cron_dow = (cursor.weekday() + 1) % 7
        dom_match = cursor.day in doms
        dow_match = cron_dow in dows
        day_ok = (dom_match or dow_match) if (not dom_any and not dow_any) else (dom_match and dow_match)
        if not day_ok:
            cursor = (cursor + timedelta(days=1)).replace(hour=0, minute=0)
            continue

        if cursor.hour not in hours:
            cursor = (cursor + timedelta(hours=1)).replace(minute=0)
            continue

        if cursor.minute not in minutes:
            cursor += timedelta(minutes=1)
            continue

        results.append(cursor)
        cursor += timedelta(minutes=1)

    return results


def format_cron_hover_markdown(expr: str, *, start: datetime | None = None) -> str:
    """Format rich hover documentation for a cron expression in ``scheduler_events``."""
    clean = expr.strip()
    res = validate_cron(clean)
    if not res.valid:
        return (
            f"### Invalid Cron: `{clean}`\n"
            f"**Error:** {res.error}\n\n"
            "Expected 5 fields: `minute hour day-of-month month day-of-week`"
        )

    parts = clean.split()
    summary = describe_cron(clean) or clean
    lines = [
        f"### Cron: `{clean}`",
        summary,
        "",
        "| Field | Value | Allowed |",
        "| --- | --- | --- |",
    ]
    for label, value, allowed in zip(_FIELD_LABELS, parts, _FIELD_RANGE_TEXT):
        lines.append(f"| {label} | `{value}` | `{allowed}` |")

    runs = next_cron_runs(clean, count=3, start=start)
    if runs:
        lines.append("\n**Next runs (UTC):**")
        for dt in runs:
            lines.append(f"- `{dt.strftime('%Y-%m-%d')} {_format_time_12h(dt.hour, dt.minute)}`")
    return "\n".join(lines)

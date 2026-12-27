"""Live-Site Bridge & Workbench Core (C15: F067, F069, F080).

Strict security & SoC boundaries:
- Zero implicit live reads; live data is NEVER persisted to the static SQLite index.
- F067 Quick Record Peeker enforces server-permission `frappe.get_list` (max 100 rows / 1 MiB),
  refusing `get_all`, `ignore_permissions`, or raw SQL.
- F069 Side-by-Side Diff preserves missing vs `None` vs `""` distinctions and relative order.
- F080 HTTP Endpoint Workbench validates dotted API route, prohibits arbitrary URLs and
  authenticated redirects, redacts secrets, and bounds responses to 1 MiB.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import json
import re
import secrets
from typing import Any, Mapping, Sequence
from urllib.parse import urlparse

MAX_PEEK_ROWS = 100
MAX_LIVE_RESPONSE_BYTES = 1024 * 1024  # 1 MiB (SLA-6)

_DOTTED_METHOD_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+$")
_ORIGIN_RE = re.compile(r"^https?://[^/\s\\?#@]+$", re.IGNORECASE)
_SENSITIVE_HEADER_KEYS = frozenset({"authorization", "cookie", "set-cookie", "x-api-key", "x-frappe-csrf-token"})
_ALLOWED_VERBS = frozenset({"GET", "POST"})


def _is_valid_http_origin(raw_origin: str) -> bool:
    clean = raw_origin.strip().rstrip("/")
    if not clean or not _ORIGIN_RE.match(clean):
        return False
    parsed = urlparse(clean)
    if parsed.scheme.lower() not in ("http", "https"):
        return False
    if not parsed.hostname or parsed.username is not None or parsed.password is not None:
        return False
    if parsed.path not in ("", "/") or parsed.params or parsed.query or parsed.fragment:
        return False
    return True


class DiffKind(StrEnum):
    ADDED_IN_LIVE = "added_in_live"
    MISSING_IN_LIVE = "missing_in_live"
    MODIFIED = "modified"
    REORDERED = "reordered"


@dataclass(frozen=True, slots=True)
class RecordPeekPlan:
    ok: bool
    doctype: str
    site: str
    fields: tuple[str, ...] = ()
    limit: int = 20
    api_method: str = "frappe.client.get_list"
    enforce_permissions: bool = True
    max_response_bytes: int = MAX_LIVE_RESPONSE_BYTES
    error: str | None = None


def build_record_peek_plan(
    *,
    site: str,
    doctype: str,
    fields: Sequence[str],
    limit: int = 20,
    ignore_permissions: bool = False,
) -> RecordPeekPlan:
    """Validate and construct a permission-enforced Quick Record Peeker request (F067)."""
    if ignore_permissions:
        return RecordPeekPlan(
            ok=False,
            doctype=doctype,
            site=site,
            error="Quick Record Peeker strictly enforces server permissions and never allows ignore_permissions.",
        )
    if not site.strip() or not doctype.strip():
        return RecordPeekPlan(ok=False, doctype=doctype, site=site, error="Site and DocType are required.")
    clean_fields = tuple(f.strip() for f in fields if isinstance(f, str) and f.strip())
    if not clean_fields:
        clean_fields = ("name", "modified")
    if limit < 1 or limit > MAX_PEEK_ROWS:
        return RecordPeekPlan(
            ok=False,
            doctype=doctype,
            site=site,
            error=f"Limit must be between 1 and {MAX_PEEK_ROWS} rows (SLA-6).",
        )
    return RecordPeekPlan(
        ok=True,
        doctype=doctype.strip(),
        site=site.strip(),
        fields=clean_fields,
        limit=limit,
        api_method="frappe.client.get_list",
        enforce_permissions=True,
        max_response_bytes=MAX_LIVE_RESPONSE_BYTES,
    )


@dataclass(frozen=True, slots=True)
class MetadataDiffEntry:
    fieldname: str
    property_name: str | None
    kind: DiffKind
    workspace_value: Any
    live_value: Any
    workspace_present: bool
    live_present: bool


def diff_workspace_vs_live_metadata(
    workspace_fields: Sequence[Mapping[str, Any]],
    live_fields: Sequence[Mapping[str, Any]],
) -> tuple[MetadataDiffEntry, ...]:
    """Compare workspace vs live DocField lists preserving missing vs None vs '' and order (F069)."""
    ws_by_name = {str(f["fieldname"]): f for f in workspace_fields if "fieldname" in f}
    live_by_name = {str(f["fieldname"]): f for f in live_fields if "fieldname" in f}
    ws_order = [str(f["fieldname"]) for f in workspace_fields if "fieldname" in f]
    live_order = [str(f["fieldname"]) for f in live_fields if "fieldname" in f]

    diffs: list[MetadataDiffEntry] = []

    for fname in ws_order:
        if fname not in live_by_name:
            diffs.append(
                MetadataDiffEntry(
                    fieldname=fname,
                    property_name=None,
                    kind=DiffKind.MISSING_IN_LIVE,
                    workspace_value=ws_by_name[fname],
                    live_value=None,
                    workspace_present=True,
                    live_present=False,
                )
            )
            continue
        wf = ws_by_name[fname]
        lf = live_by_name[fname]
        all_keys = sorted(set(wf.keys()) | set(lf.keys()))
        for key in all_keys:
            ws_has = key in wf
            live_has = key in lf
            ws_val = wf.get(key)
            live_val = lf.get(key)
            # Explicitly distinguish missing vs None vs "" (and type differences)
            if ws_has != live_has or type(ws_val) is not type(live_val) or ws_val != live_val:
                diffs.append(
                    MetadataDiffEntry(
                        fieldname=fname,
                        property_name=key,
                        kind=DiffKind.MODIFIED,
                        workspace_value=ws_val,
                        live_value=live_val,
                        workspace_present=ws_has,
                        live_present=live_has,
                    )
                )

    for fname in live_order:
        if fname not in ws_by_name:
            diffs.append(
                MetadataDiffEntry(
                    fieldname=fname,
                    property_name=None,
                    kind=DiffKind.ADDED_IN_LIVE,
                    workspace_value=None,
                    live_value=live_by_name[fname],
                    workspace_present=False,
                    live_present=True,
                )
            )

    # Check relative order among shared fields
    shared_ws = [f for f in ws_order if f in live_by_name]
    shared_live = [f for f in live_order if f in ws_by_name]
    if shared_ws != shared_live:
        diffs.append(
            MetadataDiffEntry(
                fieldname="__field_order__",
                property_name="order",
                kind=DiffKind.REORDERED,
                workspace_value=shared_ws,
                live_value=shared_live,
                workspace_present=True,
                live_present=True,
            )
        )

    return tuple(diffs)


@dataclass(frozen=True, slots=True)
class PreparedEndpointRequest:
    ok: bool
    url: str | None = None
    method: str = "POST"
    site: str = ""
    principal: str = ""
    dotted_endpoint: str = ""
    confirmation_id: str | None = None
    follow_redirects: bool = False
    max_response_bytes: int = MAX_LIVE_RESPONSE_BYTES
    redacted_headers: dict[str, str] | None = None
    error: str | None = None


def prepare_endpoint_http_request(
    *,
    origin: str,
    site: str,
    principal: str,
    dotted_endpoint: str,
    verb: str = "POST",
    headers: Mapping[str, str] | None = None,
) -> PreparedEndpointRequest:
    """Validate and prepare a single-use confirmed HTTP workbench request (F080)."""
    clean_origin = origin.strip().rstrip("/")
    if not _is_valid_http_origin(clean_origin):
        return PreparedEndpointRequest(ok=False, error="Invalid site origin URL.")
    if not site.strip():
        return PreparedEndpointRequest(ok=False, error="Active site is required.")
    ep = dotted_endpoint.strip()
    if "://" in ep or "/" in ep or not _DOTTED_METHOD_RE.match(ep):
        return PreparedEndpointRequest(
            ok=False,
            error="Endpoint must be a verified dotted Frappe Python path (raw arbitrary URLs are prohibited).",
        )
    upper_verb = verb.strip().upper()
    if upper_verb not in _ALLOWED_VERBS:
        return PreparedEndpointRequest(
            ok=False, error=f"Unsupported HTTP verb `{verb}`. Allowed: GET, POST."
        )

    redacted: dict[str, str] = {}
    for k, v in (headers or {}).items():
        if k.lower() in _SENSITIVE_HEADER_KEYS:
            redacted[k] = "<redacted>"
        else:
            redacted[k] = v

    return PreparedEndpointRequest(
        ok=True,
        url=f"{clean_origin}/api/method/{ep}",
        method=upper_verb,
        site=site.strip(),
        principal=principal.strip() or "unknown",
        dotted_endpoint=ep,
        confirmation_id=secrets.token_hex(12),
        follow_redirects=False,
        max_response_bytes=MAX_LIVE_RESPONSE_BYTES,
        redacted_headers=redacted,
    )


def classify_endpoint_response(
    http_status: int, raw_body: bytes
) -> dict[str, Any]:
    """Distinguish HTTP transport status from Frappe business-effect status with 1 MiB cap."""
    truncated = len(raw_body) > MAX_LIVE_RESPONSE_BYTES
    clipped = raw_body[:MAX_LIVE_RESPONSE_BYTES]
    text = clipped.decode("utf-8", errors="replace")
    has_exc = False
    if 200 <= http_status < 300:
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                has_exc = bool(parsed.get("exc") or parsed.get("exc_type"))
        except ValueError:
            has_exc = False
    business_ok = 200 <= http_status < 300 and not has_exc
    return {
        "http_status": http_status,
        "business_ok": business_ok,
        "truncated": truncated,
        "body_preview": text,
    }

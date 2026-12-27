"""Shared recursive converter for pygls Object (namedtuple) / SimpleNamespace LSP parameters."""

from __future__ import annotations

from dataclasses import is_dataclass
from typing import Any


def as_plain_value(value: Any) -> Any:
    """Recursively convert pygls ``Object`` (namedtuple), dataclass, or ``SimpleNamespace`` into plain dicts/lists."""
    if isinstance(value, dict):
        return {str(k): as_plain_value(v) for k, v in value.items()}
    # Must check _asdict() BEFORE (list, tuple) because pygls.protocol.Object is a namedtuple (tuple subclass).
    asdict_fn = getattr(value, "_asdict", None)
    if callable(asdict_fn):
        return {str(k): as_plain_value(v) for k, v in asdict_fn().items()}
    if is_dataclass(value) and not isinstance(value, type):
        return {
            str(k): as_plain_value(getattr(value, k))
            for k in value.__dataclass_fields__
        }
    if isinstance(value, (list, tuple)):
        return [as_plain_value(item) for item in value]
    if hasattr(value, "__dict__") and not isinstance(value, type):
        return {
            str(k): as_plain_value(v)
            for k, v in vars(value).items()
            if not str(k).startswith("_")
        }
    return value


def as_payload_dict(params: Any) -> dict[str, Any]:
    """Normalize a custom LSP request payload (dict, pygls Object, or 1-element list) into a plain dict."""
    plain = as_plain_value(params)
    if isinstance(plain, list) and len(plain) == 1 and isinstance(plain[0], dict):
        return plain[0]
    return plain if isinstance(plain, dict) else {}

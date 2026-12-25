"""Strict RFC 8259 positional JSON parser and reversible embedded-JS extractor (C08).

Parses captured JSON source once via a recursive-descent parser that:
- Preserves duplicate object members in exact source order (tracking duplicates
  without treating them as syntax errors).
- Records exact :class:`SourceSpan` coordinates on every node and member.
- Maintains exact per-character raw-offset maps for every decoded string so
  embedded JavaScript ranges (``depends_on``, ``mandatory_depends_on``,
  ``read_only_depends_on``, Property Setter values, and verified Client Script
  ``script`` bodies) map reversibly back to authored raw JSON spans.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ...spans import SourceMap, SourceSpan

_EMBEDDED_EXPR_FIELDS = frozenset(
    {"depends_on", "mandatory_depends_on", "read_only_depends_on"}
)
_SIMPLE_ESCAPES: dict[str, str] = {
    '"': '"',
    "\\": "\\",
    "/": "/",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
}
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")


@dataclass(frozen=True, slots=True)
class JsonSyntaxError:
    """Confirmed RFC 8259 syntax violation with exact root code-point span."""

    kind: str
    message: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class JsonNull:
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class JsonBool:
    value: bool
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class JsonNumber:
    raw: str
    value: int | float
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class JsonString:
    """Decoded JSON string paired with reversible raw-source span boundaries.

    ``char_raw_starts`` has length ``len(value) + 1`` where entry ``i`` is the
    raw code-point offset in the host JSON document where decoded character
    ``i`` begins, and ``char_raw_starts[-1]`` is the offset of the closing quote.
    """

    value: str
    span: SourceSpan
    char_raw_starts: tuple[int, ...]

    def decoded_to_raw_span(self, start: int, end: int) -> SourceSpan:
        """Map a half-open decoded character range ``[start, end)`` to its exact raw JSON span."""
        n = len(self.value)
        if start < 0 or end < start or end > n:
            raise ValueError(f"Decoded span [{start}, {end}) out of bounds for length {n}")
        return SourceSpan(self.char_raw_starts[start], self.char_raw_starts[end])


@dataclass(frozen=True, slots=True)
class JsonMember:
    key: JsonString
    value: JsonValue
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class JsonObject:
    members: tuple[JsonMember, ...]
    span: SourceSpan

    def get(self, key: str) -> JsonValue | None:
        """Return the last value for *key* (matching standard JSON object semantics)."""
        found: JsonValue | None = None
        for member in self.members:
            if member.key.value == key:
                found = member.value
        return found


@dataclass(frozen=True, slots=True)
class JsonArray:
    elements: tuple[JsonValue, ...]
    span: SourceSpan


JsonValue = JsonNull | JsonBool | JsonNumber | JsonString | JsonObject | JsonArray


@dataclass(frozen=True, slots=True)
class JsonDocument:
    """Immutable result of parsing a JSON source string."""

    root: JsonValue | None
    duplicate_keys: tuple[JsonMember, ...]
    errors: tuple[JsonSyntaxError, ...]
    source_map: SourceMap


@dataclass(frozen=True, slots=True)
class EmbeddedJsUnit:
    """Verified embedded JavaScript expression or program inside a Frappe JSON document."""

    mode: Literal["expression", "program"]
    field_role: str
    code: str
    host_string: JsonString
    prefix_offset: int  # 5 for "eval:", 0 for Client Script "script"

    def to_host_span(self, start: int, end: int) -> SourceSpan:
        """Map a decoded code-point range in ``self.code`` back to its raw JSON host span."""
        return self.host_string.decoded_to_raw_span(
            self.prefix_offset + start, self.prefix_offset + end
        )


class _StrictJsonParser:
    """Single-pass strict RFC 8259 recursive-descent parser with depth guard."""

    MAX_DEPTH = 128

    def __init__(self, text: str, smap: SourceMap) -> None:
        self._text = text
        self._n = len(text)
        self._smap = smap
        self._pos = 0
        self._depth = 0
        self.duplicates: list[JsonMember] = []
        self.errors: list[JsonSyntaxError] = []

    def _error(self, kind: str, message: str, start: int, end: int | None = None) -> None:
        s = max(0, min(start, self._n))
        e = s if end is None else max(s, min(end, self._n))
        self.errors.append(JsonSyntaxError(kind=kind, message=message, span=SourceSpan(s, e)))

    def _skip_ws(self) -> None:
        text = self._text
        n = self._n
        pos = self._pos
        while pos < n and text[pos] in " \t\r\n":
            pos += 1
        self._pos = pos

    def parse(self) -> JsonValue | None:
        self._skip_ws()
        if self._pos >= self._n:
            self._error("empty_document", "Empty JSON document", 0, 0)
            return None
        val = self._parse_value()
        if self.errors:
            return None
        self._skip_ws()
        if self._pos < self._n:
            self._error("trailing_tokens", "Unexpected trailing content after JSON value", self._pos, self._n)
            return None
        return val

    def _parse_value(self) -> JsonValue | None:
        self._skip_ws()
        if self._pos >= self._n:
            self._error("unexpected_eof", "Unexpected end of JSON input", self._pos, self._pos)
            return None
        ch = self._text[self._pos]
        if ch == "{":
            return self._parse_object()
        if ch == "[":
            return self._parse_array()
        if ch == '"':
            return self._parse_string()
        if ch == "-" or ch.isdigit():
            return self._parse_number()
        if self._text.startswith("true", self._pos):
            start = self._pos
            self._pos += 4
            return JsonBool(True, SourceSpan(start, self._pos))
        if self._text.startswith("false", self._pos):
            start = self._pos
            self._pos += 5
            return JsonBool(False, SourceSpan(start, self._pos))
        if self._text.startswith("null", self._pos):
            start = self._pos
            self._pos += 4
            return JsonNull(SourceSpan(start, self._pos))
        self._error("unexpected_token", f"Unexpected JSON token at offset {self._pos}", self._pos, self._pos + 1)
        return None

    def _parse_object(self) -> JsonObject | None:
        start = self._pos
        self._depth += 1
        if self._depth > self.MAX_DEPTH:
            self._error("max_depth", "JSON nesting exceeds maximum depth", start, start + 1)
            return None
        self._pos += 1  # '{'
        self._skip_ws()
        members: list[JsonMember] = []
        seen_keys: set[str] = set()

        if self._pos < self._n and self._text[self._pos] == "}":
            self._pos += 1
            self._depth -= 1
            return JsonObject((), SourceSpan(start, self._pos))

        while True:
            self._skip_ws()
            if self._pos >= self._n:
                self._error("unclosed_object", "Unclosed JSON object", start, self._pos)
                return None
            if self._text[self._pos] != '"':
                self._error(
                    "expected_key",
                    "Expected string key in JSON object",
                    self._pos,
                    min(self._pos + 1, self._n),
                )
                return None
            key_node = self._parse_string()
            if key_node is None:
                return None
            self._skip_ws()
            if self._pos >= self._n or self._text[self._pos] != ":":
                self._error("expected_colon", "Expected ':' after JSON object key", self._pos, self._pos)
                return None
            self._pos += 1  # ':'
            val_node = self._parse_value()
            if val_node is None:
                return None
            member = JsonMember(
                key=key_node,
                value=val_node,
                span=SourceSpan(key_node.span.start, val_node.span.end),
            )
            if key_node.value in seen_keys:
                self.duplicates.append(member)
            else:
                seen_keys.add(key_node.value)
            members.append(member)

            self._skip_ws()
            if self._pos >= self._n:
                self._error("unclosed_object", "Unclosed JSON object", start, self._pos)
                return None
            sep = self._text[self._pos]
            if sep == "}":
                self._pos += 1
                self._depth -= 1
                return JsonObject(tuple(members), SourceSpan(start, self._pos))
            if sep == ",":
                comma_pos = self._pos
                self._pos += 1
                self._skip_ws()
                if self._pos < self._n and self._text[self._pos] == "}":
                    self._error("trailing_comma", "Trailing comma in JSON object", comma_pos, comma_pos + 1)
                    return None
                continue
            self._error("expected_comma", "Expected ',' or '}' in JSON object", self._pos, self._pos + 1)
            return None

    def _parse_array(self) -> JsonArray | None:
        start = self._pos
        self._depth += 1
        if self._depth > self.MAX_DEPTH:
            self._error("max_depth", "JSON nesting exceeds maximum depth", start, start + 1)
            return None
        self._pos += 1  # '['
        self._skip_ws()
        elements: list[JsonValue] = []

        if self._pos < self._n and self._text[self._pos] == "]":
            self._pos += 1
            self._depth -= 1
            return JsonArray((), SourceSpan(start, self._pos))

        while True:
            val = self._parse_value()
            if val is None:
                return None
            elements.append(val)
            self._skip_ws()
            if self._pos >= self._n:
                self._error("unclosed_array", "Unclosed JSON array", start, self._pos)
                return None
            sep = self._text[self._pos]
            if sep == "]":
                self._pos += 1
                self._depth -= 1
                return JsonArray(tuple(elements), SourceSpan(start, self._pos))
            if sep == ",":
                comma_pos = self._pos
                self._pos += 1
                self._skip_ws()
                if self._pos < self._n and self._text[self._pos] == "]":
                    self._error("trailing_comma", "Trailing comma in JSON array", comma_pos, comma_pos + 1)
                    return None
                continue
            self._error("expected_comma", "Expected ',' or ']' in JSON array", self._pos, self._pos + 1)
            return None

    def _read_hex4(self, start: int) -> int | None:
        if start + 4 > self._n:
            self._error("invalid_escape", "Incomplete \\uXXXX Unicode escape", start - 2, self._n)
            return None
        digits = self._text[start : start + 4]
        if not all(ch in _HEX_DIGITS for ch in digits):
            self._error("invalid_escape", "Invalid hex digits in \\uXXXX escape", start - 2, start + 4)
            return None
        return int(digits, 16)

    def _parse_string(self) -> JsonString | None:
        start = self._pos
        self._pos += 1  # opening '"'
        chars: list[str] = []
        raw_starts: list[int] = []
        text = self._text
        n = self._n

        while self._pos < n:
            ch_pos = self._pos
            ch = text[ch_pos]
            if ch == '"':
                raw_starts.append(ch_pos)
                self._pos += 1
                return JsonString(
                    value="".join(chars),
                    span=SourceSpan(start, self._pos),
                    char_raw_starts=tuple(raw_starts),
                )
            if ord(ch) < 0x20:
                self._error("unescaped_control", "Unescaped control character in JSON string", ch_pos, ch_pos + 1)
                return None
            if ch == "\\":
                if ch_pos + 1 >= n:
                    self._error("unterminated_string", "Unterminated JSON string escape", ch_pos, n)
                    return None
                esc = text[ch_pos + 1]
                if esc in _SIMPLE_ESCAPES:
                    raw_starts.append(ch_pos)
                    chars.append(_SIMPLE_ESCAPES[esc])
                    self._pos = ch_pos + 2
                    continue
                if esc == "u":
                    code_unit = self._read_hex4(ch_pos + 2)
                    if code_unit is None:
                        return None
                    next_pos = ch_pos + 6
                    if 0xD800 <= code_unit <= 0xDBFF:
                        if next_pos + 6 <= n and text[next_pos : next_pos + 2] == "\\u":
                            low_unit = self._read_hex4(next_pos + 2)
                            if low_unit is None:
                                return None
                            if 0xDC00 <= low_unit <= 0xDFFF:
                                scalar = 0x10000 + ((code_unit - 0xD800) << 10) + (low_unit - 0xDC00)
                                raw_starts.append(ch_pos)
                                chars.append(chr(scalar))
                                self._pos = next_pos + 6
                                continue
                        self._error(
                            "unpaired_surrogate",
                            "Unpaired high UTF-16 surrogate in JSON string",
                            ch_pos,
                            next_pos,
                        )
                        return None
                    if 0xDC00 <= code_unit <= 0xDFFF:
                        self._error(
                            "unpaired_surrogate",
                            "Unpaired low UTF-16 surrogate in JSON string",
                            ch_pos,
                            next_pos,
                        )
                        return None
                    raw_starts.append(ch_pos)
                    chars.append(chr(code_unit))
                    self._pos = next_pos
                    continue
                self._error("invalid_escape", f"Invalid JSON escape sequence: \\{esc}", ch_pos, ch_pos + 2)
                return None

            raw_starts.append(ch_pos)
            chars.append(ch)
            self._pos += 1

        self._error("unterminated_string", "Unterminated JSON string literal", start, n)
        return None

    def _parse_number(self) -> JsonNumber | None:
        start = self._pos
        text = self._text
        n = self._n
        if text[self._pos] == "-":
            self._pos += 1
        if self._pos >= n:
            self._error("invalid_number", "Invalid JSON number", start, self._pos)
            return None
        if text[self._pos] == "0":
            self._pos += 1
        elif text[self._pos].isdigit():
            while self._pos < n and text[self._pos].isdigit():
                self._pos += 1
        else:
            self._error("invalid_number", "Invalid JSON number", start, self._pos + 1)
            return None

        is_float = False
        if self._pos < n and text[self._pos] == ".":
            is_float = True
            self._pos += 1
            if self._pos >= n or not text[self._pos].isdigit():
                self._error("invalid_number", "Expected digit after decimal point", start, self._pos)
                return None
            while self._pos < n and text[self._pos].isdigit():
                self._pos += 1

        if self._pos < n and text[self._pos] in ("e", "E"):
            is_float = True
            self._pos += 1
            if self._pos < n and text[self._pos] in ("+", "-"):
                self._pos += 1
            if self._pos >= n or not text[self._pos].isdigit():
                self._error("invalid_number", "Expected digit in exponent", start, self._pos)
                return None
            while self._pos < n and text[self._pos].isdigit():
                self._pos += 1

        raw = text[start : self._pos]
        value: int | float = float(raw) if is_float else int(raw)
        return JsonNumber(raw=raw, value=value, span=SourceSpan(start, self._pos))


def parse_json_document(text: str, source_map: SourceMap | None = None) -> JsonDocument:
    """Parse *text* strictly according to RFC 8259 with exact code-point spans."""
    smap = source_map if source_map is not None else SourceMap(text)
    parser = _StrictJsonParser(text, smap)
    root = parser.parse()
    return JsonDocument(
        root=root,
        duplicate_keys=tuple(parser.duplicates),
        errors=tuple(parser.errors),
        source_map=smap,
    )


def _string_prop(obj: JsonObject, key: str) -> str | None:
    val = obj.get(key)
    return val.value if isinstance(val, JsonString) else None


def extract_embedded_js_units(doc: JsonDocument) -> tuple[EmbeddedJsUnit, ...]:
    """Extract only verified Frappe embedded JavaScript units from a parsed JSON document.

    Recognized contexts:
    - DocType ``fields[*]`` / Custom Field ``depends_on``, ``mandatory_depends_on``,
      and ``read_only_depends_on`` strings starting with ``eval:`` (expression mode).
    - Property Setter records where ``property`` is one of the above and ``value``
      starts with ``eval:`` (expression mode).
    - Verified ``Client Script`` records' ``script`` string (program mode).
    """
    if doc.root is None or doc.errors:
        return ()

    units: list[EmbeddedJsUnit] = []

    def _check_eval_member(obj: JsonObject, key: str) -> None:
        val = obj.get(key)
        if isinstance(val, JsonString) and val.value.startswith("eval:"):
            units.append(
                EmbeddedJsUnit(
                    mode="expression",
                    field_role=key,
                    code=val.value[5:],
                    host_string=val,
                    prefix_offset=5,
                )
            )

    def _visit_record(obj: JsonObject) -> None:
        doctype = _string_prop(obj, "doctype")
        if doctype == "DocType":
            fields_val = obj.get("fields")
            if isinstance(fields_val, JsonArray):
                for elem in fields_val.elements:
                    if isinstance(elem, JsonObject):
                        for key in _EMBEDDED_EXPR_FIELDS:
                            _check_eval_member(elem, key)
        elif doctype == "Custom Field":
            for key in _EMBEDDED_EXPR_FIELDS:
                _check_eval_member(obj, key)
        elif doctype == "Property Setter":
            prop = _string_prop(obj, "property")
            if prop in _EMBEDDED_EXPR_FIELDS:
                val = obj.get("value")
                if isinstance(val, JsonString) and val.value.startswith("eval:"):
                    units.append(
                        EmbeddedJsUnit(
                            mode="expression",
                            field_role=prop,
                            code=val.value[5:],
                            host_string=val,
                            prefix_offset=5,
                        )
                    )
        elif doctype == "Client Script":
            script_val = obj.get("script")
            if isinstance(script_val, JsonString):
                units.append(
                    EmbeddedJsUnit(
                        mode="program",
                        field_role="script",
                        code=script_val.value,
                        host_string=script_val,
                        prefix_offset=0,
                    )
                )

    if isinstance(doc.root, JsonObject):
        _visit_record(doc.root)
    elif isinstance(doc.root, JsonArray):
        for elem in doc.root.elements:
            if isinstance(elem, JsonObject):
                _visit_record(elem)

    return tuple(units)


@dataclass(frozen=True, slots=True)
class EncodedLinkFilterUnit:
    """Verified JSON-encoded ``link_filters`` string inside a Frappe DocType/Custom Field JSON."""

    host_string: JsonString
    inner_doc: JsonDocument
    field_obj: JsonObject
    default_target_doctype: str | None

    def to_host_span(self, inner_start: int, inner_end: int) -> SourceSpan:
        """Map a raw code-point span in ``host_string.value`` back to the outer JSON document."""
        return self.host_string.decoded_to_raw_span(inner_start, inner_end)


def extract_encoded_link_filters(doc: JsonDocument) -> tuple[EncodedLinkFilterUnit, ...]:
    """Extract JSON-encoded ``link_filters`` strings with reversible outer-JSON span mapping."""
    if doc.root is None or doc.errors:
        return ()

    units: list[EncodedLinkFilterUnit] = []

    def _visit_field(obj: JsonObject) -> None:
        val = obj.get("link_filters")
        if not isinstance(val, JsonString) or not val.value.strip():
            return
        inner_doc = parse_json_document(val.value)
        units.append(
            EncodedLinkFilterUnit(
                host_string=val,
                inner_doc=inner_doc,
                field_obj=obj,
                default_target_doctype=_string_prop(obj, "options"),
            )
        )

    def _visit_record(obj: JsonObject) -> None:
        fields_val = obj.get("fields")
        if isinstance(fields_val, JsonArray):
            for elem in fields_val.elements:
                if isinstance(elem, JsonObject):
                    _visit_field(elem)
        elif _string_prop(obj, "doctype") == "Custom Field":
            _visit_field(obj)

    if isinstance(doc.root, JsonObject):
        _visit_record(doc.root)
    elif isinstance(doc.root, JsonArray):
        for elem in doc.root.elements:
            if isinstance(elem, JsonObject):
                _visit_record(elem)

    return tuple(units)


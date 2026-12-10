"""Registry signatures and Markdown shared by hover, completion and parameter hints."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
import re


@dataclass(frozen=True)
class ParsedParam:
    name: str
    label: str
    start: int
    end: int
    positional_only: bool = False
    keyword_only: bool = False
    is_vararg: bool = False
    is_kwarg: bool = False


@dataclass(frozen=True)
class ParsedSignature:
    label: str
    params: tuple[ParsedParam, ...]


def _utf16(text):
    return len(text.encode("utf-16-le")) // 2


@lru_cache(maxsize=1024)
def parse_method_signature(signature: str) -> ParsedSignature | None:
    """Split top-level parameters. LSP labels use UTF-16 code units."""
    start = signature.find("(") + 1
    if not start or signature.startswith("#"):
        return None
    params = []
    depth = 0
    quote = None
    escaped = keyword_only = False
    for i in range(start, len(signature)):
        ch = signature[i]
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}" and depth:
            depth -= 1
        elif ch in ",)" and depth == 0:
            raw = signature[start:i]
            label = raw.strip()
            if label == "/":
                params = [replace(p, positional_only=True) for p in params]
            elif label == "*":
                keyword_only = True
            elif label:
                name = re.split(r"[:=\s]", label.lstrip("*"), 1)[0]
                offset = _utf16(signature[:start + len(raw) - len(raw.lstrip())])
                vararg = label.startswith("*") and not label.startswith("**")
                params.append(ParsedParam(name, label, offset, offset + _utf16(label),
                                          keyword_only=keyword_only, is_vararg=vararg,
                                          is_kwarg=label.startswith("**")))
                keyword_only |= vararg
            if ch == ")":
                return ParsedSignature(signature, tuple(params))
            start = i + 1
    return None


def resolve_active_parameter(parsed, arg_index_1based, active_kwarg):
    if not parsed.params:
        return None
    if active_kwarg:
        for i, param in enumerate(parsed.params):
            if param.is_kwarg or (param.name == active_kwarg and not param.positional_only):
                return i
    for i, param in enumerate(parsed.params):
        if param.is_vararg or i >= arg_index_1based - 1:
            return i
    return max(0, len(parsed.params) - 1)


def _notes(spec, frappe_major):
    if spec.deprecation and spec.deprecation.applies_to_version(frappe_major):
        yield spec.deprecation.format_message(f"`{spec.name}`")
    if getattr(spec, "since", None):
        yield f"Available since Frappe v{spec.since}."
    for key, dep in getattr(spec, "deprecated_kwargs", ()):
        if dep.applies_to_version(frappe_major):
            yield dep.format_message(f"`{key}=`")


def build_signature_payload(spec, *, arg_index_1based, active_kwarg=None, doctype=None,
                            child_doctype=None, table_field=None, frappe_major=None):
    parsed = parse_method_signature(spec.signature)
    if not parsed:
        return None
    docs = [spec.summary, *_notes(spec, frappe_major)]
    if doctype:
        docs.append(f"DocType {doctype}")
    if child_doctype:
        docs.append(f"{table_field} -> {child_doctype}")
    params = []
    for i, p in enumerate(parsed.params):
        notes = [arg.semantic_kind or arg.role.value for arg in spec.args
                 if arg.pos == i or p.name in getattr(arg, "kwargs", ())]
        if notes and doctype:
            notes.append(doctype)
        if notes and child_doctype:
            notes.append(child_doctype)
        dep = dict(getattr(spec, "deprecated_kwargs", ())).get(p.name)
        if dep and dep.applies_to_version(frappe_major):
            notes.append(dep.format_message(p.name))
        params.append(dict(label=(p.start, p.end), documentation=" | ".join(notes) or None))
    return dict(label=parsed.label, documentation="\n\n".join(filter(None, docs)) or None,
                parameters=params, active_parameter=resolve_active_parameter(parsed, arg_index_1based, active_kwarg))


def format_api_hover_markdown(callee, spec, *, removed=None, doctype=None, resolved_major=16,
                              frappe_major=None, aliases=(), language="python"):
    if removed:
        return removed.format_message(f"`{callee}`", resolved_major)
    if not spec:
        return None
    tick = '`'
    fence = tick * 3
    signatures = "\n".join((spec.signature, *getattr(spec, "overloads", ())))
    parts = [f"{fence}{language}\n{signatures or callee}\n{fence}", spec.summary,
             *_notes(spec, frappe_major)]
    if doctype:
        parts.append(f"DocType **{doctype}**")
    if aliases:
        parts.append("Aliases " + ", ".join(f"{tick}{a}{tick}" for a in aliases))
    parts.extend(dict.fromkeys(a.semantic_kind for a in spec.args if a.semantic_kind))
    if spec.source_ref:
        parts.append(f"Source {tick}{spec.source_ref}{tick}")
    return "\n\n".join(filter(None, parts))


def format_field_hover_markdown(eff, field_name):
    field = eff.fields.get(field_name) if eff else None
    if not field:
        return None
    parts = [f"**{eff.name}.{field_name}**", field.label, field.fieldtype]
    if field.options and field.fieldtype in ("Link", "Table", "Table MultiSelect"):
        parts.append(f"-> {field.options}")
    for flag, label in ((field.reqd, "Required"), (field.read_only, "Read only"), (field.hidden, "Hidden")):
        if flag:
            parts.append(label)
    if field.is_custom:
        parts.append(f"Custom Field ({field.source})")
    for override in eff.property_overrides:
        if override.field_name == field_name:
            parts.append(f"Property Setter ({override.app_name}) {override.property_name} = {override.new_value}")
    return " | ".join(filter(None, parts))

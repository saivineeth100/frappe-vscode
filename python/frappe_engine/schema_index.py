"""Prepared editor schemas and reverse DocType relationships."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, replace

from .index import SnapshotMap
from .models import EffectiveDocType


def customization_targets(payload):
    raw = payload.get("records")
    records = raw if isinstance(raw, list) else [raw]
    for record in records:
        if not isinstance(record, dict):
            continue
        for key in ("dt", "doc_type"):
            if isinstance(record.get(key), str):
                yield record[key]
        default = record.get("doctype")
        for key, field in (("custom_fields", "dt"), ("property_setters", "doc_type")):
            entries = record.get(key)
            if isinstance(entries, list):
                for entry in entries:
                    if isinstance(entry, dict):
                        target = entry.get(field) or default
                        if isinstance(target, str):
                            yield target


def changed_doctypes(before, after, paths):
    names = set()
    for path in paths:
        for snapshot in (before, after):
            meta = snapshot.file_index.get(path)
            if not meta:
                continue
            _, kind = meta
            payload = snapshot.file_payloads[path]
            if kind == "doctype_json" and payload.get("name"):
                names.add(payload["name"])
            elif kind in ("fixture_json", "custom_json"):
                names.update(customization_targets(payload))
            elif kind == "python":
                adjacent = snapshot.file_payloads.get(os.path.splitext(path)[0] + ".json", {})
                if adjacent.get("name") in snapshot.doctypes:
                    names.add(adjacent["name"])
                names.update(snapshot.override_doctypes_by_module.get(payload.get("mod"), ()))
    if before.merged_hooks is not after.merged_hooks:
        for field in ("override_doctype_class", "doc_events", "doctype_js", "doctype_list_js"):
            old = getattr(before.merged_hooks, field, {})
            new = getattr(after.merged_hooks, field, {})
            changed = {key for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
            if "*" in changed:
                names.update(after.doctypes)
            names.update(changed - {"*"})
    return names


def _relationships(schema):
    for field in schema.fields.values():
        if field.fieldtype in ("Link", "Table", "Table MultiSelect"):
            target = field.options
        elif field.fieldtype == "Dynamic Link" and isinstance(field.options, str):
            controller = schema.fields.get(field.options.strip())
            target = controller.default if controller else None
        else:
            continue
        if isinstance(target, str) and target:
            yield target, {
                "source_doctype": schema.name, "app": schema.app_name,
                "fieldname": field.fieldname, "fieldtype": field.fieldtype,
                "source": field.source, "is_custom": field.is_custom,
            }
    for link in schema.links:
        if isinstance(link, dict) and isinstance(link.get("link_doctype"), str):
            yield link["link_doctype"], {
                "source_doctype": schema.name, "app": schema.app_name,
                "fieldname": link.get("link_fieldname") or "",
                "fieldtype": "DocType Link", "source": "base", "is_custom": False,
            }


def _children(schema):
    return {key: field.options.strip() for key, field in schema.fields.items()
            if field.fieldtype in ("Table", "Table MultiSelect")
            and isinstance(field.options, str) and field.options.strip()}


@dataclass(frozen=True)
class EditorSchemas:
    base: SnapshotMap[str, EffectiveDocType]
    linked: SnapshotMap[str, EffectiveDocType]
    incoming: SnapshotMap[str, dict[str, tuple]]
    table_parents: SnapshotMap[str, frozenset[str]]
    fingerprints: SnapshotMap[str, str]

    @classmethod
    def build(cls, merger, snapshot, previous=None, changed=None):
        source = previous or cls(SnapshotMap(), SnapshotMap(), SnapshotMap(), SnapshotMap(), SnapshotMap())
        base = source.base.copy()
        linked = source.linked.copy()
        incoming = source.incoming.copy()
        parents = source.table_parents.copy()
        fingerprints = source.fingerprints.copy()
        names = set(snapshot.doctypes) if changed is None else changed
        refresh_links = set(names)

        for name in names:
            refresh_links.update(parents.get(name.casefold(), ()))
            old = base.pop(name, None)
            new = merger.get_effective_doctype(name, include_child_tables=False)
            if new is not None:
                base[name] = new
            old_edges = {target for target, _ in _relationships(old)} if old else set()
            new_edges = {}
            if new:
                for target, edge in _relationships(new):
                    new_edges.setdefault(target, []).append(edge)
            for target in old_edges | new_edges.keys():
                bucket = dict(incoming.get(target, {}))
                if target in new_edges:
                    bucket[name] = tuple(new_edges[target])
                else:
                    bucket.pop(name, None)
                if bucket:
                    incoming[target] = bucket
                else:
                    incoming.pop(target, None)
            old_tables = {name.casefold() for name in _children(old).values()} if old else set()
            new_tables = {name.casefold() for name in _children(new).values()} if new else set()
            for target in old_tables | new_tables:
                bucket = parents.get(target, frozenset())
                bucket = bucket | {name} if target in new_tables else bucket - {name}
                if bucket:
                    parents[target] = bucket
                else:
                    parents.pop(target, None)

        for name in refresh_links:
            item = base.get(name)
            if item is None:
                linked.pop(name, None)
                fingerprints.pop(name, None)
                continue
            children = {}
            for field, target in _children(item).items():
                child_schema = snapshot.get_doctype(target)
                child = base.get(child_schema.name) if child_schema else None
                if child and child.name != name:
                    children[field] = child
            linked[name] = replace(item, child_tables=children) if children else item
            # The validator uses field names, types, link options and DocType flags.
            def schema_shape(schema):
                return (schema.issingle, schema.istable, schema.is_tree,
                        [(key, field.fieldtype, field.options, field.source) for key, field in schema.fields.items()],
                        schema.controller_methods, schema.override_methods)
            shape = (schema_shape(item), [(key, schema_shape(child)) for key, child in children.items()])
            fingerprints[name] = hashlib.blake2b(json.dumps(shape).encode(), digest_size=12).hexdigest()
        return cls(base, linked, incoming, parents, fingerprints)

    def get(self, name, *, include_child_tables=True):
        return (self.linked if include_child_tables else self.base).get(name)

    def incoming_links(self, name):
        bucket = self.incoming.get(name, {})
        return [edge for source in sorted(bucket) for edge in bucket[source]]
